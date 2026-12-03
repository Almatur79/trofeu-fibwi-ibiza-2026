"""Inject unavailable Auth and database connections without stopping shared services."""
import argparse
import json
from pathlib import Path
import socket
import sys
import threading
from urllib.error import HTTPError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from servidor import App


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('credentials',type=Path)
    parser.add_argument('--seconds',type=int,choices=(0,120),default=0)
    args=parser.parse_args()
    settings=json.loads(args.credentials.read_text())
    target=urlsplit(settings['db'])
    if target.hostname!='127.0.0.1' or target.path!='/trofeu_fiabilidad':
        raise ValueError('Usa solo la base desechable local de fiabilidad.')
    account=settings['accounts']['admin']
    with socket.socket() as disconnected:
        disconnected.bind(('127.0.0.1',0))
        dead_port=disconnected.getsockname()[1]
        with App(('127.0.0.1',0),settings['db'],None,auth_url='http://127.0.0.1:55999',integrated=True) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            origin=f'http://127.0.0.1:{server.server_port}'

            def call(path,body=None,token=None,expect=200):
                headers={'Authorization':'Bearer '+token} if token else {}
                if body is not None:
                    headers['Content-Type']='application/json'
                req=Request(origin+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
                try:
                    res=urlopen(req,timeout=12)
                except HTTPError as exc:
                    res=exc
                with res:
                    assert res.status==expect,(path,res.status)
                    return json.loads(res.read())

            try:
                token=call('/sandbox/auth/v1/token',{k:account[k] for k in ('email','password')})['access_token']
                live=call('/api/publico')
                base=call('/api/planificador/state',token=token)
                server.auth_url=f'http://127.0.0.1:{dead_port}'
                request={'action':'publish','confirm':True,'revision':base['revision']}
                call('/api/planificador/change',request,token,503)
                assert call('/api/publico')==live
                server.auth_url='http://127.0.0.1:55999'
                assert call('/api/planificador/state',token=token)['revision']==base['revision']
                server.db_path=urlunsplit(target._replace(netloc=target.netloc.rsplit(':',1)[0]+f':{dead_port}'))
                with server.snapshot_lock:
                    server.snapshot=None
                call('/api/publico',expect=503)
                call('/api/planificador/change',request,token,503)
                if args.seconds:
                    threading.Event().wait(args.seconds)
                    call('/api/publico',expect=503)
                    call('/api/planificador/change',request,token,503)
                server.db_path=settings['db']
                assert call('/api/publico')==live
                assert call('/api/planificador/state',token=token)['revision']==base['revision']
                print(f'Auth no disponible, PostgreSQL no disponible ({args.seconds} s prolongados) y recuperación sin cambios: verificados.')
            finally:
                server.shutdown()

if __name__=='__main__':
    main()
