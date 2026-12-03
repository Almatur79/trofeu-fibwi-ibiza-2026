"""Check issued-and-expired access tokens through a local GoTrue with short TTL."""
import json
from pathlib import Path
import sys
import threading
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from servidor import App

settings=json.loads(Path(sys.argv[1]).read_text())
dsn=urlsplit(settings['db'])
assert dsn.hostname=='127.0.0.1' and dsn.path=='/trofeu_certificacion'
with App(('127.0.0.1',0),settings['db'],None,auth_url='http://127.0.0.1:56001',integrated=True) as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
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
        def login():
            return call('/sandbox/auth/v1/token',{k:account[k] for k in ('email','password')})['access_token']
        first=login()
        prior=call('/api/planificador/state',token=first)
        threading.Event().wait(3.1)
        call('/api/planificador/state',token=first,expect=401)
        call('/api/planificador/change',{'action':'publish','confirm':True,'revision':prior['revision']},first,401)
        after=call('/api/planificador/state',token=login())
        assert prior['revision']==after['revision']
        print('GoTrue: token válido inicialmente, dos peticiones denegadas tras caducidad y revisión intacta tras nuevo acceso.')
    finally:
        server.shutdown()
        thread.join()

# Exercise the other GoTrue-backed entry mode used by the local preproduction.
with tempfile.TemporaryDirectory() as folder:
    with App(('127.0.0.1',0),Path(folder)/'empty.sqlite',None,
             auth_url='http://127.0.0.1:56001',integrated=False) as local:
        task=threading.Thread(target=local.serve_forever,daemon=True)
        task.start()
        try:
            origin=f'http://127.0.0.1:{local.server_port}'
            req=Request(origin+'/sandbox/auth/v1/token',
                headers={'Content-Type':'application/json'},
                data=json.dumps({k:account[k] for k in ('email','password')}).encode())
            with urlopen(req,timeout=8) as response:
                credentials=json.load(response)
            auth=Request(origin+'/api/planificador/state',
                          headers={'Authorization':'Bearer '+credentials['access_token']})
            with urlopen(auth,timeout=8) as response:
                assert json.load(response)['canPublish']
            print('GoTrue también validado en el modo paralelo de preproducción local.')
        finally:
            local.shutdown()
            task.join()
