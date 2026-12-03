"""One hundred isolated full tournaments using the real HTTP handler and SQLite."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import threading
from urllib.request import Request, urlopen

import oraculo as ref
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from servidor import App, Handler

SEED=2026120301
ROUNDS=('semifinal','consolation','final','third_place')
SCORE_FIELDS=('home_score','away_score','home_fair_play','away_fair_play')


def simulate(gen,folder,number):
    with App(('127.0.0.1',0),folder/f'{number}.sqlite','pruebas-http-certificacion') as app:
        origin=f'http://127.0.0.1:{app.server_port}'
        thread=threading.Thread(target=app.serve_forever,kwargs={'poll_interval':.02},daemon=True)
        thread.start()
        token=None
        def call(path,body=None):
            headers={'Authorization':'Bearer '+token} if token else {}
            if body is not None:
                headers['Content-Type']='application/json'
            req=Request(origin+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            with urlopen(req,timeout=10) as response:
                return json.load(response)
        try:
            token=call('/sandbox/auth/v1/token',{'email':'admin@trofeu.test','password':'pruebas-http-certificacion'})['access_token']
            rev=call('/api/planificador/change',{'action':'publish','confirm':True,'revision':0})['revision']
            def save(mid,data):
                nonlocal rev
                result=call('/api/planificador/score',{'match':mid,'revision':rev,'score':{'status':'finished',**data}})
                rev+=1
                return result
            group_results={}
            for mid,m in ref.FIXTURES.items():
                if m['phase']!='group':
                    continue
                payload=(0,0,0,0) if number%13==0 else tuple(gen.choices(range(8),k=4))
                group_results[mid]=payload
                save(mid,dict(zip(SCORE_FIELDS,payload)))
            projected=call('/api/planificador/competition')
            ranking={}
            for g in projected['groups']:
                key=(g['category'],g['group'])
                tiers,stats=ref.rankings(key,group_results)
                cursor=0
                for tier in tiers:
                    actual=g['rows'][cursor:cursor+len(tier)]
                    assert {r['team'] for r in actual}==tier,(number,key,tier)
                    for row in actual:
                        assert tuple(row[k] for k in ('points','gd','against','fp','played'))==stats[row['team']]
                        assert row['unresolved']==(len(tier)>1)
                    cursor+=len(tier)
                ranking[key]=[team for tier in tiers for team in sorted(tier,reverse=bool(number%2))]
                if any(len(tier)>1 for tier in tiers):
                    call('/sandbox/rest/v1/rpc/confirm_group_qualification',{'p_category_id':key[0],'p_group_name':key[1],
                        'p_team_ids':ranking[key],'p_draw_reference':f'ENSAYO-{number}'})
                    rev+=1
            winners={}
            for phase in ROUNDS:
                for mid,m in ref.FIXTURES.items():
                    if m['phase']!=phase:
                        continue
                    def resolve(source):
                        if ':' in source:
                            sign,prev=source.split(':',1)
                            return winners[prev][0 if sign=='W' else 1]
                        return ranking[m['category_id'],source[-1]][int(source[:-1])-1]
                    a,b=[resolve(m[side+'_source']) for side in ('home','away')]
                    flip=bool(gen.getrandbits(1))
                    payload={'home_score':1,'away_score':1,'home_penalties':4 if flip else 5,'away_penalties':5 if flip else 4}
                    if gen.getrandbits(1):
                        payload={'home_score':0 if flip else 3,'away_score':3 if flip else 0}
                    result=save(mid,payload)
                    assert (result['home_team_id'],result['away_team_id'])==(a,b)
                    winners[mid]=(b,a) if flip else (a,b)
            snapshot=call('/api/publico')
            assert len(snapshot['matches'])==146 and all(x['status']=='finished' for x in snapshot['matches'])
            assert len(winners)==32
            return hashlib.sha256(json.dumps([group_results,winners],sort_keys=True).encode()).hexdigest()
        finally:
            app.shutdown()
            thread.join()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--count',type=int,default=100)
    args=parser.parse_args()
    Handler.log_message=lambda *args:None
    gen=random.Random(SEED)
    values=[]
    with tempfile.TemporaryDirectory() as name:
        for i in range(args.count):
            values.append(simulate(gen,Path(name),i))
            print(json.dumps({'torneo':i+1,'partidos':146,'cruces':32,'huella':values[-1]}),flush=True)
    print(json.dumps({'semilla':SEED,'torneos_completos':len(values),'discrepancias':0,
                      'huella':hashlib.sha256(''.join(values).encode()).hexdigest()}))


if __name__=='__main__':
    main()
