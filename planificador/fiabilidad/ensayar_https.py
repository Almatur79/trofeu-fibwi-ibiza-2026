"""Exercise the two local TLS listeners with actual GoTrue field accounts."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import json
import os
import ssl
import subprocess as sp
import sys
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from urllib.parse import urlsplit

parser=argparse.ArgumentParser(description='Ensayo HTTPS de carga y reinicio en loopback.')
parser.add_argument('credentials',type=Path)
parser.add_argument('gateway',type=Path)
parser.add_argument('cert',type=Path)
parser.add_argument('key',type=Path)
parser.add_argument('logs',type=Path)
parser.add_argument('--minutes',type=int,choices=(30,60),help='Carga sostenida, con pico inicial de 1.000.')
args=parser.parse_args()
work=args.logs
work.mkdir(parents=True,exist_ok=True)
secrets=args.credentials
cfg=json.loads(secrets.read_text())
dsn=urlsplit(cfg['db'])
if dsn.hostname!='127.0.0.1' or dsn.port!=55432 or dsn.path not in ('/trofeu_cert_https','/trofeu_cert_https_v2'):
    parser.error('Usa una reconstrucción HTTPS exclusiva en loopback.')
key=cfg.get('key') or cfg.get('apikey') or cfg.get('publishable_key')
env={**os.environ,'TROFEU_SUPABASE_DB':cfg['db'],'TROFEU_SUPABASE_AUTH':'http://127.0.0.1:55999'}
if key:
    env['TROFEU_SUPABASE_KEY']=key
cert=args.cert
tls=ssl.create_default_context(cafile=str(cert))

def app():
    return sp.Popen([sys.executable,'planificador/servidor.py','--integrated','--port','3041','--preview-origin','https://127.0.0.1:3016'],env=env,stdout=backend_log,stderr=sp.STDOUT)
def call(port,path,expected=200,**kw):
    req=Request(f'https://127.0.0.1:{port}'+path,**kw)
    try:
        res=urlopen(req,context=tls,timeout=10)
    except HTTPError as exc:
        res=exc
    with res:
        assert res.status==expected,(port,path,res.status)
        return res.read()
with ExitStack() as stack:
    backend_log=stack.enter_context((work/'https-backend.log').open('w'))
    gateway_log=stack.enter_context((work/'https-gateway.log').open('w'))
    backend=app()
    stack.callback(backend.terminate)
    common=[str(args.gateway.resolve()),'-backend','127.0.0.1:3041','-tls-cert',str(cert),'-tls-key',str(args.key)]
    private=sp.Popen([*common,'-listen','127.0.0.1:3016'],stdout=gateway_log,stderr=sp.STDOUT)
    public=sp.Popen([*common,'-listen','127.0.0.1:3040','-public-only'],stdout=gateway_log,stderr=sp.STDOUT)
    stack.callback(private.terminate)
    stack.callback(public.terminate)
    time.sleep(2)
    call(3040,'/')
    call(3040,'/api/contenidos')
    call(3040,'/api/planificador/state',404)
    call(3040,'/sandbox/rest/v1/matches',404)
    call(3040,'/sandbox/auth/v1/token',404,data=b'{}')
    call(3040,'/api/publico',404,headers={'Authorization':'Bearer synthetic'})
    call(3016,'/api/planificador/state',401)
    call(3016,'/sandbox/auth/v1/token',403,data=b'{}',headers={'Origin':'https://otro.invalid'})
    print('HTTPS con CA local, separación del puerto público y rechazo de origen ajeno verificados.',flush=True)
    if args.minutes:
        command=['planificador/fiabilidad/sostenida.py',str(secrets),'--minutes',str(args.minutes)]
    else:
        command=['planificador/fiabilidad/carga_con_acta.py',str(secrets),'--backend-pid',str(backend.pid),
                 '--gateway-pid',str(public.pid)]
    sp.run([sys.executable,*command,'--ca',str(cert)],check=True)
    before=json.loads(call(3040,'/api/publico'))
    backend.terminate()
    backend.wait(timeout=10)
    time.sleep(2)
    call(3040,'/api/publico',503)
    call(3016,'/api/planificador/state',503)
    restarted=app()
    stack.callback(restarted.terminate)
    time.sleep(2)
    result=json.loads(call(3040,'/api/publico'))
    assert result==before
    print('HTTPS: durante caída, ambas entradas devuelven 503. Tras reinicio, instantánea idéntica.',flush=True)
