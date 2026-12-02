"""Loopback server for the planner, with isolated storage and test publication."""
import argparse
import hmac
import json
import logging
import os
import secrets
import sqlite3
import tempfile
import threading
import time
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from modelo import BASE, MATCHES, ROOT, ZONES, conflict_report, excel, metadata, mutate, rest_rows, solve_weather

LOG=logging.getLogger(__name__)
EDITORS={'admin','superadmin'}
ACTIONS={'move':'Mover partido','swap':'Intercambiar partidos','shift':'Cambio masivo','lock':'Cambiar bloqueo',
         'closure':'Registrar cierre','reopen':'Reabrir instalación','repair':'Reorganizar por incidencia','publish':'Publicar en pruebas'}
INITIAL={'book':BASE['partidos'],'locks':[],'closures':[]}
TEST_ACCOUNTS={'admin@trofeu.test':'admin','superadmin@trofeu.test':'superadmin','campo@trofeu.test':'field_operator'}
STATIC={'/planner-core.js':('planner-core.js','text/javascript; charset=utf-8'),
        '/planner-ui.js':('planner-ui.js','text/javascript; charset=utf-8'),
        '/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),
        '/planificador/interfaz.js':('planificador/interfaz.js','text/javascript; charset=utf-8'),
        '/planificador/estilos.css':('planificador/estilos.css','text/css; charset=utf-8')}

class ApiError(Exception):
    def __init__(self,status,message):
        super().__init__(message)
        self.status=status

@contextmanager
def connect(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

def init(path):
    with connect(path) as db:
        db.executescript("""
        create table if not exists workspace (
            id integer primary key check(id=1), revision integer not null,
            draft text not null, published text
        );
        create table if not exists history (
            revision integer primary key, actor text not null, action text not null,
            created text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            undo_state text
        );
        """)
        db.execute('insert or ignore into workspace values (1,0,?,null)',(json.dumps(INITIAL),))

class App(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,addr,path,password):
        super().__init__(addr,Handler)
        self.db_path=path
        self.password=password
        self.sessions={}
        self.session_lock=threading.Lock()
        self.solver_lock=threading.Lock()
        init(path)

class Handler(BaseHTTPRequestHandler):
    def send(self,status,data,mime='application/json; charset=utf-8',name=None,nonce=None):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        script_policy="'self'"+(f" 'nonce-{nonce}'" if nonce else '')
        self.send_header('Content-Security-Policy',f"default-src 'self'; script-src {script_policy}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if name:
            self.send_header('Content-Disposition',f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def json(self,data,status=200):
        self.send(status,json.dumps(data,ensure_ascii=False).encode())

    def body(self):
        if self.headers.get_content_type()!='application/json':
            raise ApiError(415,'Se requiere JSON.')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32_768:
                raise ApiError(413,'Tamaño de petición no admitido.')
            b=json.loads(self.rfile.read(n))
        except (ValueError,UnicodeError) as exc:
            raise ApiError(400,'JSON inválido.') from exc
        if not isinstance(b,dict):
            raise ApiError(400,'Se requiere un objeto JSON.')
        return b

    def authenticate(self,admin=False):
        header=self.headers.get('Authorization','')
        token=header[7:] if header.startswith('Bearer ') else ''
        with self.server.session_lock:
            entry=self.server.sessions.get(token)
        if not entry or entry['expires']<time.monotonic():
            raise ApiError(401,'Inicia sesión para continuar.')
        if admin and entry['role'] not in EDITORS:
            raise ApiError(403,'El cambio requiere el rol de administrador.')
        return entry,token

    def login(self):
        b=self.body()
        email,pw=b.get('email'),b.get('password')
        if not isinstance(email,str) or not isinstance(pw,str) or len(pw)>500 or not hmac.compare_digest(pw.encode(),self.server.password.encode()) or email not in TEST_ACCOUNTS:
            raise ApiError(401,'Credenciales de pruebas inválidas.')
        token=secrets.token_urlsafe(32)
        with self.server.session_lock:
            now=time.monotonic()
            self.server.sessions={k:v for k,v in self.server.sessions.items() if v['expires']>=now}
            if len(self.server.sessions)>=100:
                raise ApiError(429,'Demasiadas sesiones de pruebas.')
            self.server.sessions[token]={'id':email,'role':TEST_ACCOUNTS[email],'expires':now+3600}
        self.json({'access_token':token,'token_type':'bearer','expires_in':3600,'user':{'id':email}})

    def state(self):
        user,_=self.authenticate()
        with connect(self.server.db_path) as db:
            row=db.execute('select * from workspace where id=1').fetchone()
            history=[dict(r) for r in db.execute('select revision,actor,action,created from history order by revision desc limit 30')]
        body=json.loads(row['draft'])
        issues=conflict_report(body['book'],body['closures'])
        editor=user['role'] in EDITORS
        if not editor:
            allowed={i for i,(_,_,v,p) in body['book'].items() if v=='rafel' and p==1}
            body['book']={i:v for i,v in body['book'].items() if i in allowed}
            body['locks']=[i for i in body['locks'] if i in allowed]
            body['closures']=[c for c in body['closures'] if c['site']=='rafel']
            issues=[x for x in issues if set(x['matches']) & allowed]
            for x in issues:
                x['matches']=list(set(x['matches']) & allowed)
            history=[]
        return {**body,'role':user['role'],'edit':editor,'history':history,'conflicts':issues,
                'revision':row['revision'],'published':row['published'] is not None}

    def change(self):
        user,_=self.authenticate(admin=True)
        b=self.body()
        action=b.get('action')
        if not isinstance(action,str):
            raise ApiError(400,'Acción inválida.')
        # Read before solving. Commit later under an exclusive revision check.
        with connect(self.server.db_path) as db:
            current=db.execute('select * from workspace where id=1').fetchone()
        if type(b.get('revision')) is not int or b['revision']!=current['revision']:
            raise ApiError(409,'Hay una revisión más reciente. Actualiza el borrador.')
        old=json.loads(current['draft'])
        try:
            if action=='repair':
                if not self.server.solver_lock.acquire(blocking=False):
                    raise ApiError(429,'Ya hay una reorganización en curso.')
                try:
                    new=solve_weather(old)
                finally:
                    self.server.solver_lock.release()
            elif action=='publish':
                if b.get('confirm') is not True:
                    raise ApiError(400,'Confirma la publicación en pruebas.')
                if any(c['severity']=='error' for c in conflict_report(old['book'],old['closures'])):
                    raise ApiError(422,'Resuelve los conflictos antes de publicar.')
                new=old
            elif action=='undo':
                new=None
            else:
                new=mutate(old,b)
        except ValueError as exc:
            raise ApiError(422,str(exc)) from exc
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            revision=db.execute('select revision from workspace where id=1').fetchone()['revision']
            if revision!=current['revision']:
                raise ApiError(409,'Hay una revisión más reciente. Actualiza el borrador.')
            history_title=ACTIONS.get(action)
            undo=None
            if action=='undo':
                undoable=db.execute('select revision,action,undo_state from history where undo_state is not null order by revision desc limit 1').fetchone()
                if not undoable:
                    raise ApiError(422,'No hay cambios para deshacer.')
                new=json.loads(undoable['undo_state'])
                db.execute('update history set undo_state=null where revision=?',(undoable['revision'],))
                history_title='Deshacer · '+undoable['action']
            elif action!='publish':
                if new==old:
                    raise ApiError(422,'El cambio no modifica el borrador.')
                undo=current['draft']
            if action=='publish':
                db.execute('update workspace set revision=?,published=? where id=1',(revision+1,json.dumps(new['book'])))
            else:
                db.execute('update workspace set revision=?,draft=? where id=1',(revision+1,json.dumps(new)))
            db.execute('insert into history(revision,actor,action,undo_state) values (?,?,?,?)',
                       (revision+1,user['id'],history_title,undo))
        self.json(self.state())

    def dispatch(self,method):
        url=urlsplit(self.path)
        path=url.path
        if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
            raise ApiError(403,'Origen local inválido.')
        if method=='POST' and self.headers.get('Origin') not in (None,'http://'+self.headers['Host']):
            raise ApiError(403,'Origen inválido.')
        if method=='GET' and path in STATIC:
            file,mime=STATIC[path]
            data=(ROOT/file).read_bytes()
            nonce=None
            if file=='index.html':
                nonce=secrets.token_urlsafe(24)
                tag=f'<script nonce="{nonce}">'.encode()
                data=data.replace(b'<script>',tag+b'window.TROFEU_SANDBOX=true</script>'+tag,1)
            return self.send(200,data,mime,nonce=nonce)
        if method=='GET' and path=='/api/planificador/state':
            return self.json(self.state())
        if method=='GET' and path=='/api/planificador/meta':
            self.authenticate()
            return self.json(metadata())
        if method=='POST' and path=='/api/planificador/change':
            return self.change()
        if method=='GET' and path=='/api/planificador/excel':
            self.authenticate(admin=True)
            data=self.state()
            if any(i['severity']=='error' for i in data['conflicts']):
                raise ApiError(422,'Resuelve los conflictos antes de exportar.')
            with tempfile.TemporaryDirectory() as name:
                file=Path(name)/'calendario.xlsx'
                excel(data,file)
                return self.send(200,file.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','calendario-borrador.xlsx')
        if method=='POST' and path=='/sandbox/auth/v1/token':
            return self.login()
        if method=='POST' and path=='/sandbox/auth/v1/logout':
            _,token=self.authenticate()
            with self.server.session_lock:
                self.server.sessions.pop(token,None)
            return self.send(204,b'')
        if method=='GET' and path.startswith('/sandbox/rest/v1/'):
            table=path.removeprefix('/sandbox/rest/v1/')
            if table=='user_roles':
                user,_=self.authenticate()
                return self.json([{'role':user['role'],'user_id':user['id']}])
            if table=='field_assignments':
                user,_=self.authenticate()
                return self.json([{'user_id':'campo@trofeu.test','pitch_id':'rafel-1'}]
                                 if user['role'] in EDITORS or user['role']=='field_operator' else [])
            if table in ('match_events','group_qualifications','players'):
                self.authenticate()
                return self.json([])
            with connect(self.server.db_path) as db:
                p=db.execute('select published from workspace where id=1').fetchone()['published']
            rows=rest_rows(table,json.loads(p) if p else None)
            if rows is not None:
                query=parse_qs(url.query)
                for k,values in query.items():
                    val=values[0]
                    if k not in ('select','order') and val.startswith('eq.'):
                        rows=[r for r in rows if str(r.get(k))==val[3:]]
                return self.json(rows)
        if method!='GET' and path.startswith('/sandbox/rest/'):
            raise ApiError(403,'En esta versión de pruebas la edición se realiza en Planificador.')
        raise ApiError(404,'Ruta inexistente.')

    def respond(self,method):
        try:
            self.dispatch(method)
        except ApiError as exc:
            self.json({'message':str(exc)},exc.status)
        except (BrokenPipeError,ConnectionResetError):
            return
        except Exception:
            LOG.exception('Request failed')
            self.json({'message':'Error interno. Se conserva el borrador.'},HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_GET(self):
        self.respond('GET')

    def do_POST(self):
        self.respond('POST')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8090)
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--password',default=os.getenv('TROFEU_TEST_PASSWORD'))
    args=parser.parse_args()
    if not args.password or len(args.password)<10:
        parser.error('La contraseña de pruebas debe tener al menos 10 caracteres.')
    args.db.parent.mkdir(parents=True,exist_ok=True)
    with App(('127.0.0.1',args.port),args.db,args.password) as app:
        print(f'Pruebas aisladas en http://127.0.0.1:{app.server_port}',flush=True)
        app.serve_forever()

if __name__=='__main__':
    main()
