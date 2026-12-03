"""Loopback endurance test. Reports a checkpoint only after elapsed wall time."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import ssl
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from carga import burst

PORT=3018
RPC='/sandbox/rest/v1/rpc/'


async def run(settings,minutes,ca=None, *, historical=False):
    connection=urlsplit(settings['db'])
    tls=ssl.create_default_context(cafile=str(ca)) if ca else None
    databases=('/trofeu_cert_https','/trofeu_cert_https_v2') if tls else ('/trofeu_cert_sostenida',)
    if connection.hostname!='127.0.0.1' or connection.port!=55432 or connection.path not in databases:
        raise ValueError('Usa solo una reconstrucción exclusiva de carga en loopback.')
    if historical and tls:
        raise ValueError('El perfil histórico se ejecutó por HTTP en loopback.')
    origin='https://127.0.0.1:3016' if tls else f'http://127.0.0.1:{PORT}'
    public_port=3040 if tls else PORT
    tokens={}
    def call(path,role=None,payload=None):
        headers={'Authorization':'Bearer '+tokens[role]} if role else {}
        if payload is not None:
            headers['Content-Type']='application/json'
        req=Request(origin+path,headers=headers,data=json.dumps(payload).encode() if payload is not None else None)
        with urlopen(req,timeout=12,context=tls) as res:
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
    ordinary=Counter()
    exceptional=Counter()
    minute=-1
    wave=0
    checkpoint=False
    goals=0
    event_count=0
    while time.monotonic()<stop:
        wave_start=time.monotonic()
        elapsed=wave_start-start
        epoch=int(elapsed//60)
        peak=epoch!=minute
        extraordinary=peak and epoch==0
        readers=5000 if historical and peak else (1000 if extraordinary else 500)
        audience=asyncio.create_task(burst(readers,public_port,None,validate,tls=tls))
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
            overlapped=not audience.done()
            retry=await asyncio.to_thread(call,RPC+'operator_add_event','field_operator',event)
            assert first==retry
            goals+=kind=='goal'
            event_count+=1
            assert (await asyncio.to_thread(current))['home_score']==goals
        report=await audience
        results=report['resultados']
        total.update(results)
        (exceptional if readers!=500 else ordinary).update(results)
        write={'acta_ms':acta_ms,'acta_confirmada_con_lectores_pendientes':overlapped} if peak else {}
        print(json.dumps({'oleada':wave,'minuto':epoch,**write,**report}),flush=True)
        wave+=1
        if not checkpoint and time.monotonic()-start>=1800:
            checkpoint=True
            print(json.dumps({'checkpoint_30_min':True,'resultados':dict(total),'oleadas':wave}),flush=True)
        await asyncio.sleep(max(0,min(2.0-(time.monotonic()-wave_start),stop-time.monotonic())))
    state('finished')
    closed=await asyncio.to_thread(current)
    events=await asyncio.to_thread(call,'/sandbox/rest/v1/match_events?match_id=eq.'+fixture['id'],'admin')
    assert closed['status']=='finished' and closed['home_score']==goals
    assert len(events)==event_count and len({event['id'] for event in events})==len(events)
    print(json.dumps({'completada':True,'minutos_reales':round((time.monotonic()-start)/60,2),
                      'resultados':dict(total),'ordinario':dict(ordinary),'extraordinario':dict(exceptional),
                      'oleadas':wave,'goles_verificados':goals,'eventos_verificados':len(events),'acta_cerrada':True}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('credentials',type=Path)
    parser.add_argument('--minutes',type=int,choices=(30,60),default=60)
    parser.add_argument('--ca',type=Path)
    parser.add_argument('--historical',action='store_true')
    args=parser.parse_args()
    asyncio.run(run(json.loads(args.credentials.read_text()),args.minutes,args.ca,historical=args.historical))
