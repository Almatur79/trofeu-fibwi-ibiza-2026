"""Loopback-only progressive peak load with actual scoring writes and retries."""
import argparse
import asyncio
import json
import os
import ssl
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from carga import burst

PORT=3016
RPC='/sandbox/rest/v1/rpc/'


def sample(pid):
    proc=Path(f'/proc/{pid}')
    # utime and stime in Linux clock ticks. Parse fields after the command name.
    stat=(proc/'stat').read_text().rsplit(')',1)[1].split()
    rss=next(int(r.split()[1]) for r in (proc/'status').read_text().splitlines() if r.startswith('VmRSS:'))
    return {'cpu_ticks':int(stat[11])+int(stat[12]),'rss_kib':rss}


async def main(settings,pids,ca=None, *, historical=False):
    tls=ssl.create_default_context(cafile=str(ca)) if ca else None
    address=f'{"https" if tls else "http"}://127.0.0.1:{PORT}'
    public_port=3040 if tls else PORT
    target=urlsplit(settings['db'])
    databases = ('/trofeu_cert_https', '/trofeu_cert_https_v2') if tls else ('/trofeu_certificacion',)
    if target.hostname!='127.0.0.1' or target.port!=55432 or target.path not in databases:
        raise ValueError('Usa la reconstrucción local exclusiva del ensayo.')
    tokens={}
    def call(path,role=None,body=None):
        headers={'Authorization':'Bearer '+tokens[role]} if role else {}
        if body is not None:
            headers['Content-Type']='application/json'
        q=Request(address+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
        with urlopen(q,timeout=20,context=tls) as res:
            return json.load(res)
    for role in ('admin','field_operator'):
        info=settings['accounts'][role]
        tokens[role]=call('/sandbox/auth/v1/token',body={k:info[k] for k in ('email','password')})['access_token']
    work=call('/api/planificador/state','admin')
    assert not work['published']
    call('/api/planificador/change','admin',{'action':'publish','confirm':True,'revision':work['revision']})
    field=next(m for m in call('/sandbox/rest/v1/matches') if m['phase']=='group' and m['pitch_id']=='rafel-1')
    claim={'p_match_id':field['id'],'p_status':'live','p_updated_at':field['updated_at']}
    call(RPC+'operator_match_status','field_operator',claim)
    def row():
        return call('/sandbox/rest/v1/matches?id=eq.'+field['id'])[0]
    observed={}
    allowed=0
    def validate(payload,digest):
        if digest not in observed:
            data=json.loads(payload)
            matches=data['matches']
            same=next(m for m in matches if m['id']==field['id'])
            observed[digest]=(len(matches),same['home_score'] or 0,same['away_score'] or 0)
        length,goals,away=observed[digest]
        # Cache may legitimately display an earlier committed score.
        return length==146 and 0<=goals<=allowed and away==0
    levels=(100,500,1000,2500,5000) if historical else (500,1000)
    for allowed,users in enumerate(levels,1):
        call('/api/publico')
        baseline={key:sample(pid) for key,pid in pids.items()}
        maximum={key:row['rss_kib'] for key,row in baseline.items()}
        async def watch():
            while True:
                for key,pid in pids.items():
                    maximum[key]=max(maximum[key],sample(pid)['rss_kib'])
                await asyncio.sleep(.035)
        watch_task=asyncio.create_task(watch())
        audience=asyncio.create_task(burst(users,public_port,None,validate,tls=tls))
        await asyncio.sleep(.003)
        event={'p_match_id':field['id'],'p_team_id':field['home_team_id'],'p_event_type':'goal',
               'p_request_id':'certificacion-rafaga-'+str(users),'p_minute':allowed}
        start=time.perf_counter()
        first=await asyncio.to_thread(call,RPC+'operator_add_event','field_operator',event)
        acta_ms=round((time.perf_counter()-start)*1000,1)
        overlapped=not audience.done()
        second=await asyncio.to_thread(call,RPC+'operator_add_event','field_operator',event)
        report=await audience
        watch_task.cancel()
        assert first==second and row()['home_score']==allowed
        resources={}
        for key,pid in pids.items():
            current=sample(pid)
            resources[key]={'cpu_ms':round(1000*(current['cpu_ticks']-baseline[key]['cpu_ticks'])/os.sysconf('SC_CLK_TCK')),
                            'rss_max_kib':max(maximum[key],current['rss_kib'])}
        print(json.dumps({**report,'acta_ms':acta_ms,'acta_confirmada_con_lectores_pendientes':overlapped,
                          'goles_persistidos':allowed,'procesos':resources}),flush=True)
        await asyncio.sleep(1.2)
    latest=row()
    call(RPC+'operator_match_status','field_operator',{**claim,'p_status':'finished','p_updated_at':latest['updated_at']})
    items=call('/sandbox/rest/v1/match_events?match_id=eq.'+field['id'],'admin')
    assert len(items)==len(levels) and row()['status']=='finished' and row()['home_score']==len(levels)
    print(json.dumps({'acta_cerrada':True,'goles_verificados':row()['home_score'],'eventos_verificados':len(items)}))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('credentials',type=Path)
    p.add_argument('--backend-pid',required=True,type=int)
    p.add_argument('--gateway-pid',required=True,type=int)
    p.add_argument('--ca',type=Path)
    p.add_argument('--historical',action='store_true',help='Reproduce el perfil archivado anterior a la rectificación.')
    args=p.parse_args()
    asyncio.run(main(json.loads(args.credentials.read_text()),{'python':args.backend_pid,'pasarela':args.gateway_pid},args.ca,historical=args.historical))
