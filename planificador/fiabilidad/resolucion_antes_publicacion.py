"""Neither a result nor a committee decision can precede the published calendar."""
import json
from pathlib import Path
import sys
import threading
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modelo import MATCHES
from servidor import App

settings=json.loads(Path(sys.argv[1]).read_text())
dsn=urlsplit(settings['db'])
assert dsn.hostname=='127.0.0.1' and dsn.path=='/trofeu_cert_guardas'
with App(('127.0.0.1',0),settings['db'],None,auth_url='http://127.0.0.1:55999',integrated=True) as server:
    task=threading.Thread(target=server.serve_forever,daemon=True)
    task.start()
    base=f'http://127.0.0.1:{server.server_port}'
    def call(path,body=None,token=None,expect=200):
        headers={'Authorization':'Bearer '+token} if token else {}
        if body is not None:
            headers['Content-Type']='application/json'
        q=Request(base+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
        try:
            res=urlopen(q,timeout=8)
        except HTTPError as exc:
            res=exc
        with res:
            data=json.load(res)
            assert res.status==expect,(path,res.status)
            return data
    try:
        account=settings['accounts']['admin']
        token=call('/sandbox/auth/v1/token',{k:account[k] for k in ('email','password')})['access_token']
        state='/api/planificador/state'
        before=call(state,token=token)
        assert not before['published']
        fixture=next(mid for mid,m in MATCHES.items() if m['phase']=='group')
        row=call('/sandbox/rest/v1/matches?id=eq.'+fixture)[0]
        request={'p_match_id':fixture,'p_updated_at':row['updated_at'],'cause':'equipacion',
                 'loser':'away','reference':'RES-CERT-PREAPERTURA'}
        result=call('/sandbox/rest/v1/rpc/adjudicate_match',request,token,422)
        assert 'calendario publicado' in result['message']
        assert call(state,token=token)['revision']==before['revision']
        assert call('/sandbox/rest/v1/matches?id=eq.'+fixture)[0]['status']=='scheduled'
        print('Resolución previa a la publicación: bloqueada, sin cambios de revisión ni estado.')
    finally:
        server.shutdown()
        task.join()
