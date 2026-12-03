"""Loopback endurance test. Reports a checkpoint only after elapsed wall time."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from carga import burst

PORT=3018
RPC='/sandbox/rest/v1/rpc/'


async def run(settings,minutes):
    connection=urlsplit(settings['db'])
    if connection.hostname!='127.0.0.1' or connection.path!='/trofeu_cert_sostenida':
        raise ValueError('Usa solo trofeu_cert_sostenida en loopback.')
    origin=f'http://127.0.0.1:{PORT}'
    tokens={}
    def call(path,role=None,payload=None):
        headers={'Authorization':'Bearer '+tokens[role]} if role else {}
        if payload is not None:
            headers['Content-Type']='application/json'
        req=Request(origin+path,headers=headers,data=json.dumps(payload).encode() if payload is not None else None)
        with urlopen(req,timeout=12) as res:
            return json.load(res)
    def login(role):
        a=settings['accounts'][role]
        tokens[role]=call('/sandbox/auth/v1/token',payload={k:a[k] for k in ('email','password')})['access_token']
    for role in ('admin','field_operator'):
        login(role)
    draft=call('/api/planificador/state','admin')
    if not draft['published']:
        call('/api/planificador/change','admin',{'action':'publish','confirm':True,'revision':draft['revision']})
    fixture=next(m for m in call('/sandbox/rest/v1/matches')
                 if m['phase']=='group' and m['pitch_id']=='rafel-1' and m['status']=='scheduled')
    def current():
        return call('/sandbox/rest/v1/matches?id=eq.'+fixture['id'])[0]
    def state(status):
        return call(RPC+'operator_match_status','field_operator',{'p_match_id':fixture['id'],
                    'p_status':status,'p_updated_at':current()['updated_at']})
    state('live')
    hashes={}
    allowed=0
    def validate(payload,digest):
        if digest not in hashes:
            matches=json.loads(payload)['matches']
            row=next(x for x in matches if x['id']==fixture['id'])
            hashes[digest]=(len(matches),row['home_score'] or 0,row['away_score'] or 0)
        size,scored,away=hashes[digest]
        return size==146 and 0<=scored<=allowed and away==0
    start=time.monotonic()
    stop=start+minutes*60
    total=Counter()
    minute=-1
    wave=0
    checkpoint=False
    goals=0
    while time.monotonic()<stop:
        wave_start=time.monotonic()
        elapsed=wave_start-start
        epoch=int(elapsed//60)
        peak=epoch!=minute
        audience=asyncio.create_task(burst(5000 if peak else 500,PORT,None,validate))
        if peak:
            minute=epoch
            if epoch%10==0:
                await asyncio.to_thread(login,'field_operator')
            kind='goal' if epoch%2==0 else 'yellow_card'
            allowed+=kind=='goal'
            event={'p_match_id':fixture['id'],'p_team_id':fixture['home_team_id'],'p_event_type':kind,
                   'p_request_id':'sostenida-'+fixture['id']+'-'+str(minute),'p_minute':min(epoch+1,120)}
            began=time.monotonic()
            first=await asyncio.to_thread(call,RPC+'operator_add_event','field_operator',event)
            acta_ms=round((time.monotonic()-began)*1000,1)
            retry=await asyncio.to_thread(call,RPC+'operator_add_event','field_operator',event)
            assert first==retry
            goals+=kind=='goal'
            assert (await asyncio.to_thread(current))['home_score']==goals
        report=await audience
        total.update(report['resultados'])
        if peak:
            print(json.dumps({'minuto':minute,'acta_ms':acta_ms,**report}),flush=True)
        wave+=1
        if not checkpoint and time.monotonic()-start>=1800:
            checkpoint=True
            print(json.dumps({'checkpoint_30_min':True,'resultados':dict(total),'oleadas':wave}),flush=True)
        await asyncio.sleep(max(0,min(2.0-(time.monotonic()-wave_start),stop-time.monotonic())))
    state('finished')
    print(json.dumps({'completada':True,'minutos_reales':round((time.monotonic()-start)/60,2),
                      'resultados':dict(total),'oleadas':wave,'goles_verificados':goals,'acta_cerrada':True}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('credentials',type=Path)
    parser.add_argument('--minutes',type=int,choices=(30,60),default=60)
    args=parser.parse_args()
    asyncio.run(run(json.loads(args.credentials.read_text()),args.minutes))
