"""Loopback server for the planner, with isolated storage and test publication."""
import argparse
import base64
from datetime import datetime, timezone
import hmac
import hashlib
from uuid import UUID
import json
import logging
import os
import secrets
import sqlite3
import socket
import tempfile
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from modelo import BASE, MATCHES, ROOT, conflict_report, excel, field_id, metadata, mutate, rest_rows, solve_weather
import alojado
import premios
from codigo_acceso import LoginAttempts, OPERATIONAL, decode, revocation_until
from acta import EVENT_TYPES, totals
from audiencia_agregada_service import AggregateSQLiteAudience, DisabledAggregateAudience
from competicion import (SCORE_KEYS, U11_BEST_SECOND, confirmed_u11_branch, matches_with_results,
                         score_update, source_options, standings, u11_groups, u11_second)

LOG=logging.getLogger(__name__)
EDITORS={'admin','superadmin'}
SPORT=EDITORS|{'competition'}
ROLES=('superadmin','admin','competition','field_operator','communication','advertising')
ACTIONS={'move':'Mover partido','swap':'Intercambiar partidos','shift':'Cambio masivo','lock':'Cambiar bloqueo',
         'closure':'Registrar cierre','reopen':'Reabrir instalación','repair':'Reorganizar por incidencia','publish':'Publicar en pruebas'}
INITIAL={'book':BASE['partidos'],'locks':[],'closures':[]}
TEST_ACCOUNTS={'admin@trofeu.test':'admin','superadmin@trofeu.test':'superadmin','campo@trofeu.test':'field_operator'}
FIELD_IDS={r['id'] for r in rest_rows('pitches',None)}

STATIC={
        '/lib/quiz/quiz-ui.mjs':('lib/quiz/quiz-ui.mjs','text/javascript; charset=utf-8'),
        '/lib/quiz/quiz-day.mjs':('lib/quiz/quiz-day.mjs','text/javascript; charset=utf-8'),
        '/lib/quiz/Trofeu_Quiz_Challenge_2026.json':('lib/quiz/Trofeu_Quiz_Challenge_2026.json','application/json; charset=utf-8'),
        '/lib/premios.mjs':('lib/premios.mjs','text/javascript; charset=utf-8'),
        '/lib/audiencia.mjs':('lib/audiencia.mjs','text/javascript; charset=utf-8'),
        '/lib/descubre-ibiza.mjs':('lib/descubre-ibiza.mjs','text/javascript; charset=utf-8'),
        '/lib/actualizacion-publica.mjs':('lib/actualizacion-publica.mjs','text/javascript; charset=utf-8'),
        '/lib/acta-pendiente.mjs':('lib/acta-pendiente.mjs','text/javascript; charset=utf-8'),
        '/lib/kit-image.mjs':('lib/kit-image.mjs','text/javascript; charset=utf-8'),
        '/lib/roster-admin.mjs':('lib/roster-admin.mjs','text/javascript; charset=utf-8'),
        '/lib/roster-workbook.mjs':('lib/roster-workbook.mjs','text/javascript; charset=utf-8'),
        '/lib/roster-sheet.mjs':('lib/roster-sheet.mjs','text/javascript; charset=utf-8'),
        '/lib/roster-preview.mjs':('lib/roster-preview.mjs','text/javascript; charset=utf-8'),
        '/lib/coach-preview.mjs':('lib/coach-preview.mjs','text/javascript; charset=utf-8'),
        '/lib/roster-confirm.mjs':('lib/roster-confirm.mjs','text/javascript; charset=utf-8'),
        '/lib/ibiza/afb.webp':('lib/ibiza/afb.webp','image/webp'),
        '/lib/ibiza/carrer-conquista.webp':('lib/ibiza/carrer-conquista.webp','image/webp'),
        '/lib/ibiza/ses-salines.webp':('lib/ibiza/ses-salines.webp','image/webp'),
        '/lib/ibiza/dalt-vila.webp':('lib/ibiza/dalt-vila.webp','image/webp'),
        '/lib/ibiza/genova.webp':('lib/ibiza/genova.webp','image/webp'),
        '/lib/ibiza/marca.webp':('lib/ibiza/marca.webp','image/webp'),
        '/lib/ibiza/tribuna-sol.webp':('lib/ibiza/tribuna-sol.webp','image/webp'),
        '/lib/ibiza/ultima-hora.webp':('lib/ibiza/ultima-hora.webp','image/webp'),
        '/lib/ibiza/veloviajes.webp':('lib/ibiza/veloviajes.webp','image/webp'),
        '/planner-core.js':('planner-core.js','text/javascript; charset=utf-8'),
        '/planner-ui.js':('planner-ui.js','text/javascript; charset=utf-8'),
        '/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),
        '/planificador/interfaz.js':('planificador/interfaz.js','text/javascript; charset=utf-8'),
        '/planificador/estilos.css':('planificador/estilos.css','text/css; charset=utf-8')}

class DatabaseUnavailable(RuntimeError):
    pass


class ApiError(Exception):
    def __init__(self,status,message):
        super().__init__(message)
        self.status=status

class PostgresSession:
    """Map the planner's two transaction modes to Postgres."""
    def __init__(self,db):
        self.db=db

    def execute(self,sql,params=()):
        if sql=='begin':
            return self.db.execute('begin isolation level repeatable read read only')
        if sql=='begin immediate':
            self.db.execute('begin')
            return self.db.execute('select id from workspace where id=1 for update')
        return self.db.execute(sql.replace('?', '%s'),params)


@contextmanager
def connect(path):
    if isinstance(path,str):
        import psycopg
        from psycopg.rows import dict_row
        try:
            with psycopg.connect(path,row_factory=dict_row,connect_timeout=4,
                                 options='-c search_path=trofeu_private,pg_catalog -c statement_timeout=15000 -c lock_timeout=5000') as db:
                yield PostgresSession(db)
        except (psycopg.OperationalError,psycopg.errors.QueryCanceled,psycopg.errors.LockNotAvailable) as exc:
            raise DatabaseUnavailable from exc
        return
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

SCHEMA="""
        create table if not exists workspace (
            id integer primary key check(id=1), revision integer not null,
            draft text not null, published text
        );
        create table if not exists field_assignments (
            user_id text not null, pitch_id text not null, primary key (user_id,pitch_id)
        );
        create table if not exists catalog (
            kind text not null, id text not null, payload text not null, primary key (kind,id)
        );
        create table if not exists scores (id text primary key, payload text not null);
        create table if not exists players (id text primary key, team text not null, payload text not null);
        create table if not exists match_events (id text primary key, match_id text not null, recorded text not null, payload text not null);
        create table if not exists published_versions (
            revision integer primary key, book text not null
        );
        create table if not exists revoked_tokens (digest text primary key, expires integer not null);
        create table if not exists official (id text primary key, payload text not null);
        create table if not exists history (
            revision integer primary key, actor text not null, action text not null,
            created text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            undo_state text
        );
        """


def init(path):
    with connect(path) as db:
        if isinstance(path,str):
            new_assignments=not db.execute("select to_regclass('trofeu_private.field_assignments') as table_id").fetchone()['table_id']
            db.execute('revoke all on schema trofeu_private from public, anon, authenticated')
            pg=SCHEMA.replace("text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                              "text not null default (to_char(now() at time zone 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"'))")
            for statement in pg.split(';'):
                if statement.strip():
                    db.execute(statement)
            for table in ('workspace','catalog','field_assignments','scores','players','match_events','published_versions','official','history','revoked_tokens'):
                db.execute(f'alter table {table} enable row level security')
                db.execute(f'revoke all on table {table} from public, anon, authenticated')
        else:
            new_assignments=not db.execute("select 1 from sqlite_master where name='field_assignments'").fetchone()
            db.executescript(SCHEMA)
        db.execute('insert into workspace values (1,0,?,null) on conflict(id) do nothing',(json.dumps(INITIAL),))
        if new_assignments:
            db.execute('insert into field_assignments values (?,?) on conflict(user_id,pitch_id) do nothing',
                       ('campo@trofeu.test','rafel-1'))
        if not db.execute('select 1 from catalog limit 1').fetchone():
            for kind in ('categories','teams','venues','pitches','matches'):
                for row in rest_rows(kind,None):
                    db.execute('insert into catalog values (?,?,?) on conflict(kind,id) do nothing',
                               (kind,row['id'],json.dumps(row,ensure_ascii=False)))


class App(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=1024
    def __init__(self,addr,path,password,preview_origin=None,auth_url=None,integrated=False,publishable_key=None):
        super().__init__(addr,Handler)
        self.db_path=path
        self.password=password
        self.preview_origin=preview_origin
        self.auth_url=auth_url
        self.integrated=integrated
        self.publishable_key=publishable_key
        login_mode = os.getenv('TROFEU_PERSONAL_LOGIN') if (
            integrated and auth_url=='https://xlazediodcplxnkusakb.supabase.co/auth/v1'
        ) else None
        self.personal_login = login_mode in ('1', 'trial')
        self.personal_login_trial = login_mode == 'trial'
        self.login_attempts=LoginAttempts()
        self.sessions={}
        self.session_lock=threading.Lock()
        self.solver_lock=threading.Lock()
        self.slots=threading.BoundedSemaphore(128)
        self.snapshot_lock=threading.Lock()
        self.snapshot=None
        self.audience_slots=threading.BoundedSemaphore(1)
        if integrated:
            with connect(path) as db:
                if not db.execute('select 1 from workspace where id=1').fetchone():
                    raise RuntimeError('Falta aplicar la migración de integración.')
        else:
            init(path)
        # Fail closed: no automatic collection until the isolated candidate is
        # certified and an explicit deployment switch is authorized.
        self.audience=DisabledAggregateAudience()
        self.audience_enabled=False
        if os.getenv('TROFEU_AUDIENCIA_AGREGADA','off')=='on':
            try:
                if integrated and isinstance(path,str):
                    from audiencia_agregada_pg import PersistentAggregateAudience
                    self.audience=PersistentAggregateAudience(path)
                else:
                    self.audience=AggregateSQLiteAudience(os.getenv('TROFEU_AUDIENCIA_AGREGADA_DB','/tmp/trofeu-audiencia-agregada.sqlite'))
                self.audience_enabled=True
            except (OSError,sqlite3.Error,ImportError):
                LOG.warning('Aggregate audience unavailable; competition continues without analytics')

    def server_close(self):
        try:
            if hasattr(self,'audience'):self.audience.close()
        finally:
            super().server_close()

    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            try:
                request.settimeout(0.25)
                request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nRetry-After: 2\r\nContent-Length: 0\r\n\r\n')
            except OSError:
                pass
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    timeout=8

    def public_snapshot(self):
        with self.server.snapshot_lock:
            entry=self.server.snapshot
            if entry is not None and time.monotonic()<entry[0]:
                body=entry[1]
            else:
                body=self.build_public_snapshot()
        return self.send(200,body)

    def build_public_snapshot(self):
        with connect(self.server.db_path) as db:
            db.execute('begin')
            book,scores,official=self.competition(db)
            matches,groups=self.competition_rows(db,book,scores,official)
            if self.server.integrated:
                alojado.add_revisions(db,matches)
            catalogue={}
            for kind in ('categories','teams','venues','pitches'):
                catalogue[kind]=[json.loads(row['payload']) for row in
                    db.execute('select payload from catalog where kind=? order by id',(kind,))]
            if self.server.integrated:
                catalogue['pitches']=alojado.operational_pitches(db,matches)
                catalogue['teams']=[dict(row) for row in db.execute(
                    'select id,name,category_id,group_name,crest_url,photo_url from public.teams order by id')]
                if db.execute("select to_regclass('trofeu_private.team_crests') as installed").fetchone()['installed']:
                    revisions={row['team_id']:row['revision'] for row in
                               db.execute('select team_id,revision from trofeu_private.team_crests')}
                    for team in catalogue['teams']:
                        if team['id'] in revisions:
                            team['crest_url']=f"/api/escudos?id={team['id']}&v={revisions[team['id']]}"
                            team['crest_revision']=str(revisions[team['id']])
            report={**catalogue,'matchCount':len(matches),'matches':list(matches.values()),
                    'groups':[{'category':g['category'],'group':g['group'],'complete':g['complete'],
                       'confirmed':bool(g['complete'] and official.get(g['category']+'-'+g['group'])),
                       'order':[r['team'] for r in g['rows']],
                       'unresolved':[r['team'] for r in g['rows'] if r['unresolved']]}
                       for g in groups.values()]}
            if ('u11','C') in groups:
                report['u11Second']=u11_second(groups,official.get(U11_BEST_SECOND))
        body=json.dumps(report,ensure_ascii=False,separators=(',',':')).encode()
        self.server.snapshot=(time.monotonic()+2,body)
        return body

    def send(self,status,data,mime='application/json; charset=utf-8',name=None,nonce=None,cache='no-store'):
        if 200<=status<300 and self.command in ('POST','PATCH') and '/auth/v1/' not in self.path:
            with self.server.snapshot_lock:
                self.server.snapshot=None
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control',cache)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        script_policy="'self'"+(f" 'nonce-{nonce}'" if nonce else '')
        self.send_header('Content-Security-Policy',f"default-src 'self'; script-src {script_policy}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if name:
            self.send_header('Content-Disposition',f'attachment; filename="{name}"')
        self.end_headers()
        if self.command!='HEAD':
            self.wfile.write(data)

    def json(self,data,status=200):
        self.send(status,json.dumps(data,ensure_ascii=False).encode())

    def body(self,max_bytes=32_768):
        if self.headers.get_content_type()!='application/json':
            raise ApiError(415,'Se requiere JSON.')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=max_bytes:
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
        if self.server.auth_url:
            if not token or len(token)>4096:
                raise ApiError(401,'Inicia sesión para continuar.')
            with connect(self.server.db_path) as db:
                if db.execute('select 1 from revoked_tokens where digest=? and expires>?',
                              (hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone():
                    raise ApiError(401,'La sesión ya se ha cerrado.')
            user=self.supabase_auth('/user',token=token)
            email=user.get('email')
            identity=user.get('id') if self.server.integrated else email
            if self.server.integrated:
                with connect(self.server.db_path) as db:
                    available={row['role'] for row in db.execute('select role from public.user_roles where user_id=?',(identity,))}
                role=next((r for r in ROLES if r in available),None)
            else:
                role=TEST_ACCOUNTS.get(email)
            if role is None:
                raise ApiError(403,'La cuenta no pertenece a la organización de pruebas.')
            entry={'id':identity,'role':role,'expires':float('inf')}
        else:
            with self.server.session_lock:
                entry=self.server.sessions.get(token)
        if not entry or entry['expires']<time.monotonic():
            raise ApiError(401,'Inicia sesión para continuar.')
        if admin and entry['role'] not in SPORT:
            raise ApiError(403,'El cambio requiere el rol de administrador.')
        return entry,token

    def recheck_role(self,db,user):
        if not self.server.integrated:
            return
        if not db.execute('select 1 from public.user_roles where user_id=? and role=?',
                          (user['id'],user['role'])).fetchone():
            raise ApiError(403,'El rol ha cambiado. Vuelve a iniciar sesión.')
        db.execute("select set_config('request.jwt.claim.sub', ?, true)",(user['id'],))

    def manage_role(self,body):
        user,_=self.authenticate()
        if user['role']!='superadmin':
            raise ApiError(403,'La gestión de usuarios requiere superadministración.')
        target,role,grant=(body.get(k) for k in ('user_id','role','grant'))
        try:
            target=str(UUID(target))
        except (TypeError,AttributeError,ValueError) as exc:
            raise ApiError(422,'Identificador de usuario inválido.') from exc
        if role not in ROLES or type(grant) is not bool:
            raise ApiError(422,'Rol inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            if grant:
                try:
                    db.execute('insert into public.user_roles(user_id,role) values (?,?) on conflict do nothing',(target,role))
                except Exception as exc:
                    from psycopg.errors import ForeignKeyViolation
                    if not isinstance(exc,ForeignKeyViolation):
                        raise
                    raise ApiError(422,'La cuenta debe existir en Supabase Auth.') from exc
            else:
                if target==user['id'] and role=='superadmin':
                    raise ApiError(422,'Otra cuenta superadmin debe retirar este rol.')
                db.execute('delete from public.user_roles where user_id=? and role=?',(target,role))
            self.audit(db,user,('Conceder ' if grant else 'Retirar ')+role+' · '+target)
        return True

    @staticmethod
    def audit(db,user,action):
        revision=db.execute('update workspace set revision=revision+1 where id=1 returning revision').fetchone()['revision']
        db.execute('insert into history(revision,actor,action) values (?,?,?)',(revision,user['id'],action))

    def incident(self,body=None):
        user,_=self.authenticate()
        if user['role'] not in SPORT|{'field_operator'}:
            raise ApiError(403,'Las incidencias requieren un rol deportivo.')
        with connect(self.server.db_path) as db:
            db.execute('begin' if body is None else 'begin immediate')
            self.recheck_role(db,user)
            fields=self.assigned_fields(db,user)
            if body is None:
                rows=db.execute("""select id,pitch,starts,ends,description from incidents order by id desc limit 200""")
                return [dict(r) for r in rows if user['role'] in SPORT or r['pitch'] in fields]
            pitch,start,end,description=(body.get(k) for k in ('pitch','start','end','description'))
            if not isinstance(pitch,str) or not (alojado.active_pitch(db,pitch) if self.server.integrated else pitch in FIELD_IDS) or type(start) is not int or type(end) is not int or not 0<=start<end<=4320 or start//1440!=(end-1)//1440 or not isinstance(description,str) or not 5<=len(description.strip())<=300:
                raise ApiError(422,'Incidencia inválida.')
            if user['role'] not in SPORT and pitch not in fields:
                raise ApiError(403,'Ese terreno no está asignado a tu cuenta.')
            existing=db.execute('''select id from incidents
                where actor=? and pitch=? and starts=? and ends=? and description=?
                order by id limit 1''',(user['id'],pitch,start,end,description.strip())).fetchone()
            if existing:
                return existing
            result=db.execute('insert into incidents(actor,pitch,starts,ends,description) values (?,?,?,?,?) returning id',
                              (user['id'],pitch,start,end,description.strip())).fetchone()
            self.audit(db,user,'Incidencia · '+pitch)
            return result

    def content(self,body=None,manage=False):
        kinds={'communication':('news','notice'),'advertising':('sponsor','advertisement'),
               'superadmin':('news','notice','sponsor','advertisement')}
        user=None
        if manage or body is not None:
            user,_=self.authenticate()
            if user['role'] not in kinds:
                raise ApiError(403,'La cuenta no puede editar contenidos.')
        with connect(self.server.db_path) as db:
            db.execute('begin' if body is None else 'begin immediate')
            if user:
                self.recheck_role(db,user)
            if body is None:
                sql='select id::text,kind,title,body,url,published,revision from public.trofeu_content'
                if not manage:
                    return [dict(r) for r in db.execute(sql+' where published order by updated_at desc')]
                return [dict(r) for r in db.execute(sql+' order by updated_at desc') if r['kind'] in kinds[user['role']]]
            key,kind,title,details,url,published,revision=(body.get(k) for k in
                ('id','kind','title','body','url','published','revision'))
            valid_url=isinstance(url,str) and len(url)<=400 and urlsplit(url).scheme=='https' and urlsplit(url).hostname and not urlsplit(url).username
            if kind not in kinds[user['role']]:
                raise ApiError(403,'Tu cuenta no puede editar este tipo de contenido.')
            if not isinstance(title,str) or not 1<=len(title.strip())<=120 or not isinstance(details,str) or len(details)>3000 or type(published) is not bool or (url not in (None,'') and not valid_url):
                raise ApiError(422,'Contenido inválido.')
            if key is None:
                row=db.execute("""insert into public.trofeu_content(kind,title,body,url,published)
                    values (?,?,?,?,?) returning id::text,revision""",(kind,title.strip(),details,url or None,published)).fetchone()
            else:
                try:
                    key=str(UUID(key))
                except (TypeError,ValueError,AttributeError) as exc:
                    raise ApiError(422,'Identificador inválido.') from exc
                if type(revision) is not int:
                    raise ApiError(422,'Falta la revisión del contenido.')
                row=db.execute("""update public.trofeu_content set title=?,body=?,url=?,published=?,
                   revision=revision+1,updated_at=clock_timestamp()
                   where id=? and kind=? and revision=? returning id::text,revision""",
                   (title.strip(),details,url or None,published,key,kind,revision)).fetchone()
                if not row:
                    raise ApiError(409,'Contenido desactualizado.')
            self.audit(db,user,'Contenido · '+kind+' · '+row['id'])
            return row

    def supabase_auth(self,path,body=None,token=None):
        headers={'Content-Type':'application/json'}
        if self.server.publishable_key:
            headers['apikey']=self.server.publishable_key
        if token:
            headers['Authorization']='Bearer '+token
        request=Request(self.server.auth_url+path,headers=headers,
                        data=json.dumps(body).encode() if body is not None else None)
        try:
            with urlopen(request,timeout=10) as response:
                data=response.read()
                return json.loads(data) if data else None
        except HTTPError as exc:
            if exc.code in (400,401,403,422):
                raise ApiError(401,'Sesión o credenciales inválidas.') from exc
            raise ApiError(503,'Supabase Auth no está disponible.') from exc
        except (URLError,TimeoutError) as exc:
            raise ApiError(503,'No se pudo contactar con Supabase Auth.') from exc

    def login(self):
        b=self.body()
        email,pw=b.get('email'),b.get('password')
        using_code='code' in b
        if using_code:
            if not self.server.personal_login or set(b)!={'code'}:
                raise ApiError(401,'Credenciales inválidas.')
            try:
                email,pw=decode(b['code'])
            except ValueError as exc:
                raise ApiError(401,'Credenciales inválidas.') from exc
        if self.server.auth_url:
            if not isinstance(email,str) or (not self.server.integrated and email not in TEST_ACCOUNTS) or not isinstance(pw,str) or len(pw)>500:
                raise ApiError(401,'Credenciales de pruebas inválidas.')
            key=hashlib.sha256(email.strip().lower().encode()).digest()
            if self.server.personal_login and not self.server.login_attempts.admit(key):
                raise ApiError(429,'Demasiados intentos. Espera un minuto.')
            session=self.supabase_auth('/token?grant_type=password',{'email':email,'password':pw})
            if self.server.personal_login:
                with connect(self.server.db_path) as db:
                    available={row['role'] for row in db.execute('select role from public.user_roles where user_id=?',
                                                                 (session['user']['id'],))}
                role=next((r for r in ROLES if r in available),None)
                if role is None or (using_code and role not in OPERATIONAL) or (
                    not using_code and role in OPERATIONAL and not self.server.personal_login_trial
                ):
                    raise ApiError(401,'Credenciales inválidas.')
                self.server.login_attempts.success(key)
            return self.json({k:session[k] for k in ('access_token','token_type','expires_in')}|{'user':{'id':session['user']['id'] if self.server.integrated else email}})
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

    @staticmethod
    def competition(db):
        p=db.execute('select published from workspace where id=1').fetchone()['published']
        scores={r['id']:json.loads(r['payload']) for r in db.execute('select * from scores')}
        official={r['id']:json.loads(r['payload']) for r in db.execute('select * from official')}
        return json.loads(p) if p else None,scores,official

    def competition_rows(self,db,book,scores,official):
        fixtures=alojado.match_inventory(db) if self.server.integrated else None
        return matches_with_results(book,scores,official,fixtures)

    def competition_state(self):
        self.authenticate(admin=True)
        with connect(self.server.db_path) as db:
            db.execute('begin')
            book,scores,official=self.competition(db)
            rows,groups=self.competition_rows(db,book,scores,official)
            if self.server.integrated:
                alojado.add_revisions(db,rows)
        return {'published':book is not None,'matches':list(rows.values()),'groups':list(groups.values())}

    def assigned_fields(self,db,user):
        if self.server.integrated:
            return {alojado.PITCHES[r['pitch_id']] for r in db.execute(
                'select pitch_id from public.field_assignments where user_id=?',(user['id'],))
                if r['pitch_id'] in alojado.PITCHES}
        return {r['pitch_id'] for r in db.execute('select pitch_id from field_assignments where user_id=?',(user['id'],))}

    def can_manage(self,db,user,row):
        return user['role'] in SPORT or (user['role']=='field_operator' and row.get('pitch_id') in self.assigned_fields(db,user))

    def update_assignment(self,body):
        user,_=self.authenticate(admin=True)
        if user['role']!='superadmin':
            raise ApiError(403,'Solo superadministración puede cambiar las asignaciones.')
        target,pitch,grant=(body.get(k) for k in ('user_id','pitch_id','grant'))
        if not isinstance(target,str) or (not self.server.integrated and TEST_ACCOUNTS.get(target)!='field_operator') or not isinstance(pitch,str) or type(grant) is not bool:
            raise ApiError(422,'Responsable o campo inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            if self.server.integrated:
                if pitch not in alojado.PITCHES.values() or grant and not alojado.active_pitch(db,pitch):
                    raise ApiError(422,'Campo inválido o inactivo.')
                if not db.execute("select 1 from public.user_roles where user_id::text=? and role='field_operator'",(target,)).fetchone():
                    raise ApiError(422,'La cuenta no tiene rol de campo.')
                hosted=alojado.hosted_pitch(pitch)
                if grant:
                    change=db.execute('insert into public.field_assignments(user_id,pitch_id,assigned_by) values (?,?,?) on conflict do nothing',(target,hosted,user['id']))
                else:
                    change=db.execute('delete from public.field_assignments where user_id=? and pitch_id=?',(target,hosted))
            elif grant:
                change=db.execute('insert into field_assignments values (?,?) on conflict(user_id,pitch_id) do nothing',(target,pitch))
            else:
                change=db.execute('delete from field_assignments where user_id=? and pitch_id=?',(target,pitch))
            if change.rowcount:
                rev=db.execute('select revision from workspace where id=1').fetchone()['revision']+1
                db.execute('update workspace set revision=? where id=1',(rev,))
                db.execute('insert into history(revision,actor,action) values (?,?,?)',
                           (rev,user['id'],('Asignar' if grant else 'Retirar')+' · '+target+' · '+pitch))
        return True

    def update_score(self,mid,body,expected=None,require_revision=False,field=False):
        user,_=self.authenticate(admin=not field)
        if not isinstance(mid,str):
            raise ApiError(400,'Partido inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']
            if require_revision and (type(expected) is not int or rev!=expected):
                raise ApiError(409,'Hay una revisión más reciente. Actualiza el borrador.')
            book,scores,official=self.competition(db)
            rows,_=self.competition_rows(db,book,scores,official)
            current=rows.get(mid)
            if not current:
                raise ApiError(400,'Partido inválido.')
            if book is None:
                raise ApiError(422,'Publica el calendario de pruebas antes de registrar resultados.')
            if self.server.integrated and not require_revision:
                alojado.add_revisions(db,rows)
            if not self.can_manage(db,user,current):
                raise ApiError(403,'Partido fuera de tu asignación.')
            if field and current['status']=='scheduled' and body.get('status')=='live':
                body={**body,'scoring_mode':'events','home_score':0,'away_score':0,'home_fair_play':0,'away_fair_play':0}
            if field and current['scoring_mode']=='manual' and body.get('scoring_mode')!='events':
                raise ApiError(422,'Este partido no tiene un acta en directo.')
            if not require_revision and expected!=current['updated_at']:
                raise ApiError(409,'Marcador desactualizado.')
            allowed=SCORE_KEYS|{'venue','pitch_id','kickoff_at'}
            if set(body)-allowed:
                raise ApiError(422,'Datos de marcador inválidos.')
            for k in ('venue','pitch_id','kickoff_at'):
                if k not in body:
                    continue
                new,old=body[k],current[k]
                if k=='kickoff_at' and isinstance(new,str) and isinstance(old,str):
                    try:
                        new,old=(datetime.fromisoformat(x.replace('Z','+00:00')) for x in (new,old))
                    except ValueError as exc:
                        raise ApiError(422,'Fecha inválida.') from exc
                if new!=old:
                    raise ApiError(422,'Los cambios de horario se hacen en el planificador.')
            try:
                payload=score_update(current,body)
            except ValueError as exc:
                raise ApiError(422,str(exc)) from exc
            if self.server.integrated:
                scores[mid]=payload
                alojado.store_results(db,self.competition_rows(db,book,scores,official)[0],mid)
            db.execute('insert into scores values (?,?) on conflict(id) do update set payload=excluded.payload',(mid,json.dumps(payload)))
            db.execute('update workspace set revision=? where id=1',(rev+1,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev+1,user['id'],'Marcador · '+mid))
        return {**current,**payload}

    def event(self,body,cancel=False):
        user,_=self.authenticate()
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            book,scores,official=self.competition(db)
            rows,_=self.competition_rows(db,book,scores,official)
            key=body.get('p_event_id' if cancel else 'request_id')
            if not isinstance(key,str) or not 1<=len(key)<=80:
                raise ApiError(400,'Identificador de acta inválido.')
            previous=db.execute('select payload from match_events where id=?',(key,)).fetchone()
            saved=json.loads(previous['payload']) if previous else None
            mid=saved['match_id'] if cancel and saved else body.get('match_id')
            row=rows.get(mid) if isinstance(mid,str) else None
            if not row or not self.can_manage(db,user,row):
                raise ApiError(403,'Partido fuera de tu asignación.')
            if saved and (cancel or saved['match_id']==mid and saved['actor']==user['id']):
                if cancel and saved['cancelled_at'] is None:
                    pass
                elif cancel or all(saved.get(k)==body.get(k) for k in ('team_id','player_id','event_type','minute')):
                    return saved
                else:
                    raise ApiError(409,'La petición ya identifica otro acontecimiento.')
            elif saved:
                raise ApiError(409,'Identificador ya utilizado.')
            if row['status'] not in ('live','halftime') or row['scoring_mode']!='events':
                raise ApiError(422,'El acta solo se puede modificar durante el partido.')
            now=datetime.now(timezone.utc).isoformat()
            if cancel:
                if not saved:
                    raise ApiError(404,'Acontecimiento inexistente.')
                item={**saved,'cancelled_at':now,'cancelled_by':user['id']}
            else:
                team,player,kind,minute=(body.get(k) for k in ('team_id','player_id','event_type','minute'))
                if team not in (row['home_team_id'],row['away_team_id']) or not isinstance(kind,str) or kind not in EVENT_TYPES or (minute is not None and (type(minute) is not int or not 0<=minute<=120)):
                    raise ApiError(422,'Acontecimiento inválido.')
                if player is not None and (not isinstance(player,str) or not db.execute('select 1 from players where id=? and team=?',(player,team)).fetchone()):
                    raise ApiError(422,'El jugador debe pertenecer al equipo del acta.')
                item={'id':key,'match_id':mid,'team_id':team,'player_id':player,'event_type':kind,
                      'minute':minute,'created_at':now,'actor':user['id'],'cancelled_at':None}
            db.execute('insert into match_events values (?,?,?,?) on conflict(id) do update set payload=excluded.payload',(key,mid,item['created_at'],json.dumps(item)))
            events=[json.loads(r['payload']) for r in db.execute('select payload from match_events where match_id=? order by recorded,id',(mid,))]
            try:
                payload={**scores[mid],**totals(row,events),'updated_at':now}
            except ValueError as exc:
                raise ApiError(422,str(exc)) from exc
            if self.server.integrated:
                alojado.store_event(db,item)
                scores[mid]=payload
                alojado.store_results(db,self.competition_rows(db,book,scores,official)[0],mid)
            db.execute('update scores set payload=? where id=?',(json.dumps(payload),mid))
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']+1
            db.execute('update workspace set revision=? where id=1',(rev,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev,user['id'],('Anular acta · ' if cancel else 'Acta · ')+mid))
        return item

    @staticmethod
    def same_revision(stored,expected):
        if not isinstance(expected,str):
            return False
        try:
            return datetime.fromisoformat(stored)==datetime.fromisoformat(expected)
        except ValueError:
            return False

    def clear_dependencies(self,db,mid,scores,official):
        fixtures=alojado.match_inventory(db) if self.server.integrated else MATCHES
        fixture=fixtures.get(mid)
        if not fixture:
            raise ApiError(400,'Partido inválido.')
        for other,target in fixtures.items():
            result=scores.get(other,target)
            if target['category_id']!=fixture['category_id'] or other==mid:
                continue
            sources=source_options(target['home_source'])+source_options(target['away_source'])
            depends=(fixture['phase']=='group' and target['phase']!='group') or (
                'W:'+mid in sources or 'L:'+mid in sources)
            if depends and (result.get('status','scheduled')!='scheduled' or result.get('home_score') is not None):
                raise ApiError(422,'No se puede rectificar una fase si ya ha comenzado un cruce dependiente.')
        if fixture['phase']=='group':
            key=fixture['category_id']+'-'+fixture['group_name']
            db.execute('delete from official where id=?',(key,))
            previous_order=official.pop(key,None)
            if fixture['category_id']=='u11':
                self.invalidate_u11_selection(db,official)
            if self.server.integrated:
                alojado.clear_group(db,fixture['category_id'],fixture['group_name'])
        else:
            previous_order=None
        return previous_order

    def adjudicate(self,mid,expected,body):
        user,_=self.authenticate(admin=True)
        if user['role'] not in EDITORS:
            raise ApiError(403,'La resolución requiere dirección.')
        cause,reference,side=(body.get(k) for k in ('cause','reference','loser'))
        if cause not in ('incomparecencia','equipacion','inferioridad') or side not in ('home','away'):
            raise ApiError(422,'Causa o equipo sancionado inválidos.')
        if not isinstance(reference,str) or not 5<=len(reference.strip())<=260:
            raise ApiError(422,'Indica la referencia de la resolución del Comité.')
        if not isinstance(mid,str):
            raise ApiError(400,'Partido inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            book,scores,official=self.competition(db)
            if book is None:
                raise ApiError(422,'El partido debe pertenecer al calendario publicado.')
            rows=alojado.add_revisions(db,self.competition_rows(db,book,scores,official)[0])
            row=rows.get(mid)
            if not row:
                raise ApiError(400,'Partido inválido.')
            if not self.same_revision(row['updated_at'],expected):
                raise ApiError(409,'Marcador desactualizado.')
            if not row['home_team_id'] or not row['away_team_id']:
                raise ApiError(422,'Los equipos del partido no están confirmados.')
            if cause=='inferioridad' and row['category_id'] in ('u11','u12'):
                raise ApiError(422,'El supuesto de inferioridad requiere revisión específica para fútbol 7.')
            previous=self.clear_dependencies(db,mid,scores,official)
            winner='away' if side=='home' else 'home'
            prior=scores.get(mid,{k:row.get(k) for k in SCORE_KEYS})
            winner_goals,loser_goals=row[winner+'_score'],row[side+'_score']
            preserve=cause=='inferioridad' and winner_goals is not None and loser_goals is not None and winner_goals>loser_goals
            payload={**prior,'status':'finished','home_penalties':None,'away_penalties':None,
                     winner+'_score':winner_goals if preserve else 3,
                     side+'_score':loser_goals if preserve else 0,'updated_at':datetime.now(timezone.utc).isoformat()}
            scores[mid]=payload
            alojado.store_results(db,self.competition_rows(db,book,scores,official)[0],mid)
            db.execute('insert into scores values (?,?) on conflict(id) do update set payload=excluded.payload',
                       (mid,json.dumps(payload)))
            db.execute('insert into corrections(match_id,actor,reason,prior_score,prior_group) values (?,?,?,?,?)',
                       (mid,user['id'],cause+' · '+reference.strip(),json.dumps(prior),json.dumps(previous)))
            self.audit(db,user,'Resolución del Comité · '+mid)
        return payload

    def reopen_score(self,mid,expected,reason=None):
        user,_=self.authenticate(admin=True)
        if user['role'] not in EDITORS:
            raise ApiError(403,'La rectificación requiere dirección.')
        if self.server.integrated and (not isinstance(reason,str) or not 5<=len(reason.strip())<=300):
            raise ApiError(422,'Indica el motivo de la rectificación.')
        if not isinstance(mid,str):
            raise ApiError(400,'Partido inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            book,scores,official=self.competition(db)
            row=scores.get(mid)
            if not row or not self.same_revision(row['updated_at'],expected):
                raise ApiError(409,'Marcador desactualizado.')
            if row['status']!='finished':
                raise ApiError(422,'El partido debe estar finalizado.')
            previous_order=self.clear_dependencies(db,mid,scores,official)
            payload={**row,'status':'live','home_penalties':None,'away_penalties':None,
                     'updated_at':datetime.now(timezone.utc).isoformat()}
            if self.server.integrated:
                scores[mid]=payload
                alojado.store_results(db,self.competition_rows(db,book,scores,official)[0],mid)
                db.execute('insert into corrections(match_id,actor,reason,prior_score,prior_group) values (?,?,?,?,?)',
                           (mid,user['id'],reason.strip(),json.dumps(row),json.dumps(previous_order)))
            db.execute('update scores set payload=? where id=?',(json.dumps(payload),mid))
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']+1
            db.execute('update workspace set revision=? where id=1',(rev,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',
                       (rev,user['id'],'Reabrir marcador · '+mid))
        return payload

    def add_player(self,body):
        user,_=self.authenticate(admin=not self.server.integrated)
        field=user['role']=='field_operator'
        if user['role'] not in SPORT and not (self.server.integrated and field):
            raise ApiError(403,'La gestión de dorsales requiere un rol deportivo.')
        team,number,name=(body.get(k) for k in ('team_id','shirt_number','full_name'))
        if not isinstance(team,str) or (not self.server.integrated and team not in metadata()['teams']) or type(number) is not int or not 1<=number<=99:
            raise ApiError(422,'Equipo o dorsal inválido.')
        if field and name is not None:
            raise ApiError(403,'El responsable de campo solo puede preparar dorsales anónimos.')
        if name is not None and (not isinstance(name,str) or len(name.strip())>100):
            raise ApiError(422,'Nombre inválido.')
        key=f'{team}-{number}'
        player={'id':key,'team_id':team,'shirt_number':number,'full_name':(name or '').strip() or f'Dorsal {number}'}
        with connect(self.server.db_path) as db:
            if self.server.integrated:
                db.execute('begin immediate')
                self.recheck_role(db,user)
                if not db.execute('select 1 from public.teams where id=?',(team,)).fetchone():
                    raise ApiError(422,'Equipo inválido.')
                if field:
                    mid=body.get('match')
                    book,scores,official=self.competition(db)
                    rows,_=self.competition_rows(db,book,scores,official)
                    match=rows.get(mid) if isinstance(mid,str) else None
                    if not match or not self.can_manage(db,user,match) or team not in (match['home_team_id'],match['away_team_id']) or match['status'] not in ('live','halftime'):
                        raise ApiError(403,'El dorsal debe ser de un partido activo de tu campo.')
                    existing=db.execute('select payload from players where id=?',(key,)).fetchone()
                    if existing:
                        saved=json.loads(existing['payload'])
                        return {**saved,'full_name':f'Dorsal {saved["shirt_number"]}'}
                alojado.store_player(db,player)
            db.execute('insert into players values (?,?,?) on conflict(id) do update set payload=excluded.payload',(key,team,json.dumps(player)))
            if self.server.integrated:
                self.audit(db,user,'Dorsal · '+key)
        return player

    def authorize_roster(self):
        user,token=self.authenticate()
        if user['role']!='superadmin' or not self.server.integrated or self.server.auth_url!='https://xlazediodcplxnkusakb.supabase.co/auth/v1':
            raise ApiError(403,'Solo superadministración de pruebas.')
        return user,token

    def team_crest(self,team,revision):
        if not team or not revision:
            raise ApiError(404,'Escudo no disponible.')
        with connect(self.server.db_path) as db:
            row=db.execute('select image from trofeu_private.team_crests where team_id=? and revision::text=?',
                           (team,revision)).fetchone()
        if not row:
            raise ApiError(404,'Escudo no disponible.')
        return self.send(200,base64.b64decode(row['image'].split(',',1)[1]),'image/webp',
                         cache='private, max-age=86400, immutable')

    def save_crest(self):
        user,_=self.authenticate()
        if user['role']!='superadmin':
            raise ApiError(403,'Solo superadministración puede actualizar escudos.')
        body=self.body(max_bytes=185000)
        if set(body)!={'team','revision','image','source'} or not isinstance(body['team'],str):
            raise ApiError(422,'Identifica el equipo y el escudo.')
        team,source,image=body['team'],body['source'],body['image']
        if (image is None)==(source is None) or (source is not None and
            (not isinstance(source,str) or source==team)):
            raise ApiError(422,'Selecciona una imagen o un equipo de origen.')
        if image is not None:
            from equipaciones import normalize_crest
            try:
                image=normalize_crest(image)
            except ValueError as exc:
                raise ApiError(422,str(exc)) from exc
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            if not db.execute('select 1 from public.teams where id=?',(team,)).fetchone():
                raise ApiError(404,'Equipo desconocido.')
            current=db.execute('select revision::text from trofeu_private.team_crests where team_id=?',(team,)).fetchone()
            if body['revision']!=(current['revision'] if current else None):
                raise ApiError(409,'Hay una edición más reciente. Actualiza el catálogo.')
            if source is not None:
                saved=db.execute('select image from trofeu_private.team_crests where team_id=?',(source,)).fetchone()
                if not saved:
                    raise ApiError(404,'El equipo de origen no tiene un escudo cargado.')
                image=saved['image']
            saved=db.execute("""insert into trofeu_private.team_crests(team_id,image) values (?,?)
                on conflict(team_id) do update set image=excluded.image,revision=gen_random_uuid()
                returning revision::text""",(team,image)).fetchone()
            self.audit(db,user,'Escudo · '+team)
        return {'revision':saved['revision']}

    def published_squad(self, team):
        with connect(self.server.db_path) as db:
            db.execute('begin')
            if not db.execute('select 1 from public.teams where id=?',(team,)).fetchone():
                raise ApiError(404,'Equipo desconocido.')
            players = db.execute("""select shirt_number, full_name from public.players
                where team_id=? and published is true order by shirt_number""",(team,))
            result = {'players':[dict(row) for row in players], 'coaches':[]}
            permission = db.execute("select has_table_privilege(current_user,'public.coaches','select') as allowed").fetchone()
            if permission['allowed']:
                coaches = db.execute("""select full_name, role from public.coaches
                    where team_id=? and published is true order by full_name, role""",(team,))
                result['coaches'] = [dict(row) for row in coaches]
        return result

    def team_kits(self,team,body=None):
        if not self.server.integrated:
            raise ApiError(404,'Equipaciones no disponibles.')
        user=None
        if body is not None:
            user,_=self.authenticate()
            if user['role'] not in EDITORS:
                raise ApiError(403,'Solo dirección puede editar equipaciones.')
            required={'team','home_kit_url','revision'}
            if set(body) not in (required,required|{'away_kit_url'}) or (body['revision'] is not None and not isinstance(body['revision'],str)):
                raise ApiError(400,'Formato de equipaciones inválido.')
            from equipaciones import normalize_kit
            try:
                home=normalize_kit(body['home_kit_url'])
                away=normalize_kit(body.get('away_kit_url'))
            except ValueError as exc:
                raise ApiError(422,str(exc)) from exc
        with connect(self.server.db_path) as db:
            db.execute('begin immediate' if user else 'begin')
            if not isinstance(team,str) or not db.execute('select 1 from public.teams where id=?',(team,)).fetchone():
                raise ApiError(404,'Equipo desconocido.')
            if user:
                self.recheck_role(db,user)
                current=db.execute('select updated_at from public.team_kits where team_id=?',(team,)).fetchone()
                revision=current['updated_at'].isoformat() if current else None
                if body['revision']!=revision:
                    raise ApiError(409,'Hay una edición más reciente. Revisa las equipaciones antes de guardar.')
                db.execute("""insert into public.team_kits(team_id,home_kit_url,away_kit_url) values (?,?,?)
                    on conflict(team_id) do update set home_kit_url=excluded.home_kit_url,
                        away_kit_url=case when ? then excluded.away_kit_url else team_kits.away_kit_url end,
                        updated_at=clock_timestamp()""",(team,home,away,'away_kit_url' in body))
                self.audit(db,user,'Equipaciones · '+team)
            row=db.execute('select home_kit_url,away_kit_url,updated_at from public.team_kits where team_id=?',(team,)).fetchone()
            return {'home_kit_url':row['home_kit_url'],'away_kit_url':row['away_kit_url'],
                    'revision':row['updated_at'].isoformat()} if row else {
                        'home_kit_url':None,'away_kit_url':None,'revision':None}

    def roster_existing(self,team):
        user=self.authorize_roster()[0]
        if not isinstance(team,str) or not __import__('re').fullmatch(r'[A-Za-z0-9_-]{1,100}',team):
            raise ApiError(400,'Equipo inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin')
            self.recheck_role(db,user)
            return db.execute('select trofeu_private.roster_existing(?) as roster',(team,)).fetchone()['roster']

    def roster_preview(self):
        self.authorize_roster()
        if self.headers.get_content_type()!='application/octet-stream':
            raise ApiError(415,'Se requiere un archivo XLSX.')
        try:
            size=int(self.headers.get('Content-Length','0'))
        except ValueError:
            raise ApiError(400,'Tamaño inválido.')
        if not 0<size<=2*1024*1024:
            raise ApiError(413,'Archivo demasiado grande.')
        from roster_xlsx import read_roster_workbook
        try:
            raw=self.rfile.read(size)
            if len(raw)!=size:
                raise ValueError('Archivo incompleto')
            return read_roster_workbook(raw)
        except ValueError as exc:
            detail=str(exc)
            if detail.startswith(('Jugadores · fila ','Entrenadores · fila ')):
                raise ApiError(422,detail) from None
            raise ApiError(422,'Excel inválido o no admitido.') from None
        except Exception:
            raise ApiError(422,'Excel inválido o no admitido.') from None

    def roster_rpc(self,body,user):
        from psycopg import errors

        if set(body)!={'p_team','p_category','p_players','p_coaches'}:
            raise ApiError(400,'Formato de importación incorrecto.')
        for key in ('p_players','p_coaches'):
            if not isinstance(body[key],list) or len(body[key])>1000:
                raise ApiError(400,'Plantilla inválida.')
        for player in body['p_players']:
            if not isinstance(player,dict) or type(player.get('shirt_number')) is not int or not 1<=player['shirt_number']<=99:
                raise ApiError(422,'Dorsal fuera del rango 1–99.')
        try:
            with connect(self.server.db_path) as db:
                db.execute('begin immediate')
                self.recheck_role(db,user)
                row=db.execute('select public.import_roster(?, ?, ?::jsonb, ?::jsonb) as result', (
                    body['p_team'], body['p_category'], json.dumps(body['p_players']), json.dumps(body['p_coaches']),
                )).fetchone()
                return row['result']
        except errors.InsufficientPrivilege as exc:
            raise ApiError(403,'Importación no autorizada.') from exc
        except (errors.RaiseException,errors.DataException,errors.IntegrityError) as exc:
            raise ApiError(422,'Importación rechazada; revisa la plantilla.') from exc

    @staticmethod
    def invalidate_u11_selection(db,official):
        if official.pop(U11_BEST_SECOND,None) is not None:
            db.execute('delete from official where id=?',(U11_BEST_SECOND,))

    def confirm_best_second(self,body):
        user,_=self.authenticate(admin=True)
        if user['role'] not in EDITORS or not self.server.integrated:
            raise ApiError(403,'La confirmación del mejor segundo requiere dirección.')
        choice={key:body.get(key) for key in ('group','team','reference')}
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            revision=db.execute('select revision from workspace where id=1').fetchone()['revision']
            book,scores,official=self.competition(db)
            if isinstance(choice['reference'],str):
                choice['reference']=choice['reference'].strip()
            recorded=official.get(U11_BEST_SECOND)==choice
            if not recorded and (type(body.get('revision')) is not int or body['revision']!=revision):
                raise ApiError(409,'Hay una revisión más reciente, actualiza antes de confirmar.')
            fixtures=alojado.match_inventory(db)
            if u11_groups(fixtures) is None:
                raise ApiError(422,'Este inventario no tiene tres grupos Sub-11.')
            if not recorded and any(row['category_id']=='u11' and row['phase']!='group'
                   and (scores.get(mid,row)['status']!='scheduled' or scores.get(mid,row).get('home_score') is not None)
                   for mid,row in fixtures.items()):
                raise ApiError(422,'Hay cruces Sub-11 iniciados.')
            try:
                _,tables=matches_with_results(book,scores,{k:v for k,v in official.items() if k!=U11_BEST_SECOND},fixtures)
                confirmed_u11_branch(tables,choice)
                if recorded:
                    return {'group':choice['group'],'team':choice['team']}
                official[U11_BEST_SECOND]=choice
                rows,_=matches_with_results(book,scores,official,fixtures)
            except ValueError as exc:
                raise ApiError(422,str(exc)) from exc
            db.execute('insert into official values (?,?) on conflict(id) do update set payload=excluded.payload',
                       (U11_BEST_SECOND,json.dumps(choice)))
            alojado.store_bracket(db,rows)
            self.audit(db,user,'Mejor segundo Sub-11 · '+choice['team']+' · '+choice['reference'])
        return {'group':choice['group'],'team':choice['team']}

    def qualification_rpc(self,action,body):
        user,_=self.authenticate(admin=True)
        if user['role'] not in EDITORS:
            raise ApiError(403,'Solo dirección puede confirmar clasificaciones.')
        c=body.get('p_category_id')
        if not isinstance(c,str) or c not in {m['category_id'] for m in MATCHES.values()}:
            raise ApiError(400,'Categoría inválida.')
        if action=='assign_knockout_teams':
            return sum(m['phase']!='group' and m['category_id']==c and bool(m['home_team_id'] and m['away_team_id'])
                       for m in self.competition_state()['matches'])
        g,ids=body.get('p_group_name'),body.get('p_team_ids')
        if not isinstance(g,str) or not isinstance(ids,list) or any(not isinstance(i,str) for i in ids):
            raise ApiError(400,'Clasificación inválida.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
            book,scores,official=self.competition(db)
            fixtures=alojado.match_inventory(db) if self.server.integrated else MATCHES
            effective={mid:{**row,**scores.get(mid,{})} for mid,row in fixtures.items()}
            table=standings(c,g,effective,{},fixtures)
            expected={r['team'] for r in table['rows']}
            if not table['complete'] or len(ids)!=len(expected) or set(ids)!=expected:
                raise ApiError(422,'El grupo debe estar completo y el orden incluir todos sus equipos.')
            reference=body.get('p_draw_reference')
            if self.server.integrated and any(r['unresolved'] for r in table['rows']):
                if not isinstance(reference,str) or not 5<=len(reference.strip())<=200:
                    raise ApiError(422,'Falta la referencia del sorteo del Comité.')
                reference=reference.strip()
            else:
                reference=None
            tie_groups={r['team']:r['tie_group'] for r in table['rows']}
            if [tie_groups[i] for i in ids]!=[r['tie_group'] for r in table['rows']]:
                raise ApiError(422,'Solo se puede ordenar manualmente un empate que siga sin resolver.')
            if any(r['category_id']==c and r['phase']!='group' and (r['status']!='scheduled' or r.get('home_score') is not None)
                   for r in effective.values()):
                raise ApiError(422,'Hay eliminatorias iniciadas en esta categoría.')
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']
            if self.server.integrated:
                alojado.store_group(db,c,g,ids,user['id'])
                if c=='u11' and official.get(c+'-'+g)!=ids:
                    self.invalidate_u11_selection(db,official)
                official[c+'-'+g]=ids
                alojado.store_bracket(db,self.competition_rows(db,book,scores,official)[0])
            db.execute('insert into official values (?,?) on conflict(id) do update set payload=excluded.payload',(c+'-'+g,json.dumps(ids)))
            db.execute('update workspace set revision=? where id=1',(rev+1,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev+1,user['id'],'Clasificación · '+c+' '+g+' · '+', '.join(ids)
                        +(' · Sorteo '+reference if reference else '')))
        return True

    def state(self):
        user,_=self.authenticate()
        with connect(self.server.db_path) as db:
            db.execute('begin')
            row=db.execute('select * from workspace where id=1').fetchone()
            public,scores,official=self.competition(db)
            versions=[r['revision'] for r in db.execute('select revision from published_versions order by revision desc limit 30')]
            inventory=alojado.match_inventory(db) if self.server.integrated else MATCHES
            assigned=self.assigned_fields(db,user) if user['role'] not in SPORT else set()
            history=[dict(r) for r in db.execute('select revision,actor,action,created from history order by revision desc limit 30')]
        body=json.loads(row['draft'])
        fixed={i for i,r in scores.items() if r['status']!='scheduled' or r.get('home_score') is not None}
        body['locks']=sorted(fixed|set(body['locks']))
        scheduler_supported=alojado.supports_historical_schedule(inventory)
        if not scheduler_supported:
            body['book']=alojado.published_slots(inventory) if public is not None else {}
            body['locks']=[mid for mid in body['locks'] if mid in inventory]
        issues=conflict_report(body['book'],body['closures']) if scheduler_supported else []
        sporting_user=user['role'] in SPORT
        if not sporting_user:
            if user['role']!='field_operator':
                raise ApiError(403,'El calendario interno requiere un rol deportivo.')
            if self.server.integrated and scheduler_supported:
                body['book']=public or {}
            allowed={i for i,(_,_,v,p) in body['book'].items() if field_id(v,p) in assigned}
            body['book']={i:v for i,v in body['book'].items() if i in allowed}
            body['locks']=[i for i in body['locks'] if i in allowed]
            body['closures']=[c for c in body['closures'] if any(field_id(c['site'],p) in assigned
                              for p in (range(3) if c.get('pitch') is None else (c['pitch'],)))]
            issues=[x for x in issues if set(x['matches']) & allowed]
            for x in issues:
                x['matches']=list(set(x['matches']) & allowed)
            history=[]
        return {**body,'role':user['role'],'sporting':sporting_user,'edit':sporting_user and scheduler_supported,
                'canPublish':scheduler_supported and user['role'] in EDITORS,'history':history,'conflicts':issues,
                'revision':row['revision'],'published':row['published'] is not None,'versions':versions if sporting_user else [],
                'schedulerSupported':scheduler_supported}

    def change(self):
        user,_=self.authenticate(admin=True)
        b=self.body()
        action=b.get('action')
        if not isinstance(action,str):
            raise ApiError(400,'Acción inválida.')
        # Read before solving. Commit later under an exclusive revision check.
        with connect(self.server.db_path) as db:
            db.execute('begin')
            current=db.execute('select * from workspace where id=1').fetchone()
            public,scores,_=self.competition(db)
            if self.server.integrated and not alojado.supports_historical_schedule(alojado.match_inventory(db)):
                raise ApiError(409,'La edición de horarios requiere un modelo del inventario activo.')
        if type(b.get('revision')) is not int or b['revision']!=current['revision']:
            raise ApiError(409,'Hay una revisión más reciente. Actualiza el borrador.')
        old=json.loads(current['draft'])
        fixed={i for i,r in scores.items() if r['status']!='scheduled' or r.get('home_score') is not None}
        original_locks=set(old['locks'])
        old['locks']=sorted(fixed|original_locks)
        if action=='lock' and isinstance(b.get('match'),str) and b['match'] in fixed:
            raise ApiError(422,'El partido ya tiene actividad deportiva.')
        try:
            if action=='repair':
                if not self.server.solver_lock.acquire(blocking=False):
                    raise ApiError(429,'Ya hay una reorganización en curso.')
                try:
                    new=solve_weather(old)
                finally:
                    self.server.solver_lock.release()
            elif action=='publish':
                if user['role'] not in EDITORS:
                    raise ApiError(403,'Solo dirección puede publicar.')
                if b.get('confirm') is not True:
                    raise ApiError(400,'Confirma la publicación en pruebas.')
                if any(c['severity']=='error' for c in conflict_report(old['book'],old['closures'])):
                    raise ApiError(422,'Resuelve los conflictos antes de publicar.')
                new=old
            elif action in ('undo','restore'):
                new=None
            else:
                new=mutate(old,b)
        except ValueError as exc:
            raise ApiError(422,str(exc)) from exc
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            self.recheck_role(db,user)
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
            elif action=='restore':
                version=b.get('version')
                if type(version) is not int:
                    raise ApiError(400,'Versión inválida.')
                saved=db.execute('select book from published_versions where revision=?',(version,)).fetchone()
                if not saved:
                    raise ApiError(404,'Versión publicada inexistente.')
                new={**old,'book':json.loads(saved['book'])}
                undo=current['draft']
                history_title=f'Recuperar publicación {version}'
            elif action!='publish':
                if new==old:
                    raise ApiError(422,'El cambio no modifica el borrador.')
                undo=current['draft']
            if any(new['book'][i]!=old['book'][i] for i in fixed):
                raise ApiError(422,'El cambio afecta a un partido con actividad deportiva.')
            if action=='publish' and public and any(new['book'][i]!=public[i] for i in fixed):
                raise ApiError(422,'Hay partidos con actividad cuyo turno publicado debe conservarse.')
            new['locks']=sorted(set(new['locks'])-(fixed-original_locks))
            if action=='publish':
                if self.server.integrated:
                    alojado.store_schedule(db,new['book'])
                book=json.dumps(new['book'])
                db.execute('update workspace set revision=?,published=? where id=1',(revision+1,book))
                db.execute('insert into published_versions values (?,?)',(revision+1,book))
            else:
                db.execute('update workspace set revision=?,draft=? where id=1',(revision+1,json.dumps(new)))
            db.execute('insert into history(revision,actor,action,undo_state) values (?,?,?,?)',
                       (revision+1,user['id'],history_title,undo))
        self.json(self.state())

    def dispatch(self,method):
        url=urlsplit(self.path)
        path=url.path
        local_hosts={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
        public=self.server.preview_origin
        host=self.headers.get('Host')
        if host not in local_hosts and (not public or host!=urlsplit(public).netloc):
            raise ApiError(403,'Origen local inválido.')
        if method in ('POST','PATCH') and self.headers.get('Origin') not in (None,'http://'+host if host in local_hosts else public,public):
            raise ApiError(403,'Origen inválido.')
        if method=='GET' and path in STATIC:
            file,mime=STATIC[path]
            data=(ROOT/file).read_bytes()
            nonce=None
            if file=='index.html':
                nonce=secrets.token_urlsafe(24)
                tag=f'<script nonce="{nonce}">'.encode()
                data=data.replace(b'<script>',tag+b'window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED='+str(self.server.integrated).lower().encode()+b';window.TROFEU_PERSONAL_LOGIN='+str(self.server.personal_login).lower().encode()+b';window.TROFEU_PERSONAL_LOGIN_TRIAL='+str(self.server.personal_login_trial).lower().encode()+b';window.TROFEU_AUDIENCIA_AGREGADA='+str(self.server.audience_enabled).lower().encode()+b'</script>'+tag,1)
            return self.send(200,data,mime,nonce=nonce)
        if self.server.integrated and path in ('/api/organizacion/voto-rival','/api/organizacion/premios'):
            user,_=self.authenticate()
            ballot_route=path.endswith('/voto-rival')
            if user['role'] not in (SPORT|{'field_operator'} if ballot_route else SPORT):
                raise ApiError(403,'Se requiere un rol de competición.')
            if method=='POST' and not ballot_route and user['role'] not in EDITORS:
                raise ApiError(403,'La confirmación requiere dirección.')
            if method not in ('GET','POST'):
                raise ApiError(405,'Método no admitido.')
            body=self.body(max_bytes=2048) if method=='POST' else {}
            try:
                with connect(self.server.db_path) as db:
                    if method=='POST':
                        self.recheck_role(db,user)
                    else:
                        db.execute('begin')
                    if ballot_route:
                        mid=body.get('match') if method=='POST' else parse_qs(url.query).get('match',[None])[0]
                        match=premios.fixture(db,mid) if isinstance(mid,str) and len(mid)<=100 else None
                        if not match or not self.can_manage(db,user,{'pitch_id':alojado.PITCHES.get(match['pitch_id'])}):
                            raise ApiError(403,'Partido fuera de tu asignación.')
                        result=premios.save_ballot(db,match,user['id'],body) if method=='POST' else premios.ballot(db,match)
                    else:
                        result=premios.confirm_winner(db,user['id'],body) if method=='POST' else premios.overview(db)
            except premios.AwardError as exc:
                raise ApiError(exc.status,str(exc)) from exc
            return self.json(result)
        if method=='POST' and path=='/api/audiencia/visita':
            if self.headers.get('Sec-GPC')=='1' or self.headers.get('DNT')=='1' or self.headers.get('Authorization'):
                return self.send(204,b'')
            channel=self.headers.get('X-Trofeu-Audience','technical')
            if not self.server.audience_slots.acquire(blocking=False):
                return self.send(204,b'')
            try:
                self.server.audience.track(channel,self.body(max_bytes=300),time.time())
            except sqlite3.Error:
                pass  # Audience data is expendable when operational resources are constrained.
            finally:
                self.server.audience_slots.release()
            return self.send(204,b'')
        if method=='GET' and path=='/api/organizacion/audiencia':
            user,_=self.authenticate()
            if user['role'] not in EDITORS:
                raise ApiError(403,'El informe de audiencia requiere administración.')
            query=parse_qs(url.query)
            try:
                start=datetime.fromisoformat(query['start'][0])
                end=datetime.fromisoformat(query['end'][0])
                if start.tzinfo is None or end.tzinfo is None:
                    raise ValueError
                result=self.server.audience.report(start,end,query.get('channel',['public'])[0],time.time())
            except (KeyError,ValueError,OverflowError):
                raise ApiError(400,'Intervalo o tráfico inválido.') from None
            except (sqlite3.Error,OSError):
                raise ApiError(503,'Las estadísticas no están disponibles temporalmente.') from None
            return self.json(result)
        if self.server.integrated:
            if method=='GET' and path=='/api/escudos':
                query=parse_qs(url.query)
                return self.team_crest(query.get('id',[None])[0],query.get('v',[None])[0])
            if method=='POST' and path=='/api/escudos':
                return self.json(self.save_crest())
            if method=='POST' and path=='/api/organizacion/roles':
                return self.json(self.manage_role(self.body()))
            if method in ('GET','POST') and path=='/api/organizacion/incidencias':
                return self.json(self.incident(self.body() if method=='POST' else None))
            if method in ('GET','POST') and path=='/api/organizacion/contenidos':
                return self.json(self.content(self.body() if method=='POST' else None,manage=True))
            if method=='GET' and path=='/api/contenidos':
                return self.json(self.content())
        if self.server.integrated and method=='GET' and path=='/api/plantilla-publicada':
            return self.json(self.published_squad(parse_qs(url.query).get('team',[''])[0]))
        if method=='GET' and path=='/api/equipaciones':
            return self.json(self.team_kits(parse_qs(url.query).get('team',[''])[0]))
        if method=='POST' and path=='/api/equipaciones':
            body=self.body(max_bytes=370_000)
            return self.json(self.team_kits(body.get('team'),body))
        if method=='GET' and path=='/api/plantillas/template':
            self.authorize_roster()
            from roster_xlsx import roster_template
            return self.send(200,roster_template(),
                             'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                             'Plantilla-Trofeu.xlsx')
        if method=='GET' and path=='/api/plantillas/existing':
            return self.json(self.roster_existing(parse_qs(url.query).get('team',[''])[0]))
        if method=='POST' and path=='/api/plantillas/preview':
            return self.json(self.roster_preview())
        if method=='GET' and path=='/api/publico':
            return self.public_snapshot()
        if method=='GET' and path=='/api/planificador/state':
            return self.json(self.state())
        if method=='GET' and path=='/api/planificador/meta':
            user,_=self.authenticate()
            if user['role'] not in SPORT|{'field_operator'}:
                raise ApiError(403,'El calendario interno requiere un rol deportivo.')
            if self.server.integrated:
                with connect(self.server.db_path) as db:
                    inventory=alojado.match_inventory(db)
                    result=metadata(inventory,{row['id']:row for row in db.execute('select id,name from public.teams')})
                    fields=alojado.operational_pitches(db,inventory)
                    if user['role']=='field_operator':
                        assigned=self.assigned_fields(db,user)
                        fields=[field for field in fields if field['id'] in assigned]
                    result['fields']=[
                        {'id':field['id'],'label':field['name'],'site':field['venue_id'],
                         'pitch':int(field['id'].rsplit('-',1)[1])} for field in fields
                    ]
                    sites={field['site'] for field in result['fields']}
                    result['sites']={site:name for site,name in result['sites'].items() if site in sites}
                    return self.json(result)
            return self.json(metadata())
        if method=='POST' and path=='/api/planificador/change':
            return self.change()
        if method=='GET' and path=='/api/planificador/competition':
            return self.json(self.competition_state())
        if method=='POST' and path=='/api/planificador/score':
            self.authenticate(admin=True)
            data=self.body()
            if not isinstance(data.get('score'),dict):
                raise ApiError(400,'Marcador inválido.')
            return self.json(self.update_score(data.get('match'),data['score'],data.get('revision'),True))
        if method=='POST' and path=='/sandbox/rest/v1/players':
            return self.json(self.add_player(self.body()),201)
        if method=='POST' and path=='/sandbox/rest/v1/match_events':
            return self.json(self.event(self.body()),201)
        if method=='POST' and path.startswith('/sandbox/rest/v1/rpc/'):
            action=path.rsplit('/',1)[1]
            if action=='import_roster':
                user,_=self.authorize_roster()
                return self.json(self.roster_rpc(self.body(max_bytes=1_048_576),user))
            if action=='update_test_field_assignment':
                return self.json(self.update_assignment(self.body()))
            if self.server.integrated and action=='adjudicate_match':
                b=self.body()
                return self.json(self.adjudicate(b.get('p_match_id'),b.get('p_updated_at'),b))
            if action=='reopen_match_score':
                b=self.body()
                return self.json(self.reopen_score(b.get('p_match_id'),b.get('p_updated_at'),b.get('p_reason')))
            if action=='cancel_match_event':
                return self.json(self.event(self.body(),cancel=True))
            if action=='operator_add_event':
                b=self.body()
                return self.json(self.event({k:b.get('p_'+k) for k in ('match_id','team_id','player_id','event_type','minute','request_id')}))
            if action=='operator_match_status':
                b=self.body()
                score={k:b.get('p_'+k) for k in ('status','home_penalties','away_penalties')}
                return self.json(self.update_score(b.get('p_match_id'),score,b.get('p_updated_at'),field=True))
            if action=='can_manage_match':
                user,_=self.authenticate()
                mid=self.body().get('p_match_id')
                with connect(self.server.db_path) as db:
                    db.execute('begin')
                    rows,_=self.competition_rows(db,*self.competition(db))
                    return self.json(isinstance(mid,str) and mid in rows and self.can_manage(db,user,rows[mid]))
        if method=='PATCH' and path=='/sandbox/rest/v1/matches':
            self.authenticate(admin=True)
            query=parse_qs(url.query)
            mid=query.get('id',[''])[0]
            updated=query.get('updated_at',[''])[0]
            if not mid.startswith('eq.') or not updated.startswith('eq.'):
                raise ApiError(400,'Especifica partido y revisión del marcador.')
            return self.json([self.update_score(mid[3:],self.body(),updated[3:])])
        if method=='POST' and path=='/api/planificador/confirm-u11-second':
            return self.json(self.confirm_best_second(self.body()))
        if method=='POST' and path in ('/sandbox/rest/v1/rpc/confirm_group_qualification','/sandbox/rest/v1/rpc/assign_knockout_teams'):
            self.authenticate(admin=True)
            return self.json(self.qualification_rpc(path.rsplit('/',1)[1],self.body()))
        if method=='GET' and path=='/api/planificador/excel':
            self.authenticate(admin=True)
            data=self.state()
            if not data['schedulerSupported']:
                raise ApiError(409,'La exportación de horarios requiere un modelo del inventario activo.')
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
            if self.server.auth_url:
                self.supabase_auth('/logout?scope=local',{},token)
                now=int(time.time())
                with connect(self.server.db_path) as db:
                    db.execute('delete from revoked_tokens where expires<=?',(now,))
                    db.execute('insert into revoked_tokens values (?,?) on conflict(digest) do update set expires=excluded.expires where excluded.expires>revoked_tokens.expires',
                               (hashlib.sha256(token.encode()).hexdigest(),revocation_until(token,now)))
            else:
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
                with connect(self.server.db_path) as db:
                    if self.server.integrated:
                        if user['role'] in EDITORS:
                            rows=db.execute('select user_id::text,pitch_id from public.field_assignments order by user_id,pitch_id')
                            return self.json([{**r,'pitch_id':alojado.PITCHES[r['pitch_id']]} for r in rows if r['pitch_id'] in alojado.PITCHES])
                        return self.json([{'user_id':user['id'],'pitch_id':p} for p in self.assigned_fields(db,user)])
                    if user['role'] in EDITORS:
                        rows=db.execute('select * from field_assignments order by user_id,pitch_id')
                    else:
                        rows=db.execute('select * from field_assignments where user_id=? order by pitch_id',(user['id'],))
                    return self.json([dict(r) for r in rows])
            if table in ('match_events','players'):
                user,_=self.authenticate()
                query=parse_qs(url.query)
                with connect(self.server.db_path) as db:
                    db.execute('begin')
                    rows,_=self.competition_rows(db,*self.competition(db))
                    if table=='match_events':
                        mid=query.get('match_id',[''])[0].removeprefix('eq.')
                        if mid not in rows or not self.can_manage(db,user,rows[mid]):
                            raise ApiError(403,'Partido fuera de tu asignación.')
                        values=db.execute('select payload from match_events where match_id=? order by recorded,id',(mid,))
                    else:
                        value=query.get('team_id',[''])[0]
                        ids=value[4:-1].split(',') if value.startswith('in.(') and value.endswith(')') else [value.removeprefix('eq.')]
                        fields=self.assigned_fields(db,user)
                        allowed={r[k] for r in rows.values() if user['role'] in SPORT or r['pitch_id'] in fields
                                 for k in ('home_team_id','away_team_id')}
                        all_players=[json.loads(r['payload']) for r in db.execute('select payload from players')]
                        visible=[p for p in all_players if p['team_id'] in allowed and p['team_id'] in ids]
                        if self.server.integrated and user['role']=='field_operator':
                            visible=[{'id':p['id'],'team_id':p['team_id'],'shirt_number':p['shirt_number'],
                                      'full_name':f'Dorsal {p["shirt_number"]}'} for p in visible]
                        return self.json(visible)
                    return self.json([json.loads(r['payload']) for r in values])
            with connect(self.server.db_path) as db:
                db.execute('begin')
                public,scores,official=self.competition(db)
                if table=='matches':
                    matches=self.competition_rows(db,public,scores,official)[0]
                    if self.server.integrated:
                        alojado.add_revisions(db,matches)
                if table=='pitches' and self.server.integrated:
                    catalog=alojado.operational_pitches(db,alojado.match_inventory(db))
                elif table in ('categories','teams','venues','pitches'):
                    catalog=[json.loads(r['payload']) for r in
                             db.execute('select payload from catalog where kind=? order by id',(table,))]
            if table=='matches':
                rows=list(matches.values())
            elif table=='group_qualifications':
                self.authenticate(admin=True)
                rows=[{'category_id':key.rsplit('-',1)[0],'group_name':key[-1],'position':i,'team_id':team}
                      for key,ids in official.items() if key!=U11_BEST_SECOND for i,team in enumerate(ids,1)]
            else:
                rows=catalog if table in ('categories','teams','venues','pitches') else None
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
        except DatabaseUnavailable:
            self.json({'message':'Base de datos temporalmente no disponible. Revisa antes de repetir.'},
                      HTTPStatus.SERVICE_UNAVAILABLE)
        except (BrokenPipeError,ConnectionResetError,socket.timeout):
            return
        except Exception:
            LOG.exception('Request failed')
            self.json({'message':'Error interno. Se conserva el borrador.'},HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_GET(self):
        self.respond('GET')

    def do_POST(self):
        self.respond('POST')

    def do_PATCH(self):
        self.respond('PATCH')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8090)
    parser.add_argument('--db',type=Path)
    parser.add_argument('--integrated',action='store_true')
    parser.add_argument('--preview-origin',default=os.getenv('TROFEU_PREVIEW_ORIGIN'))
    parser.add_argument('--bind',default='127.0.0.1')
    pg=os.getenv('TROFEU_SUPABASE_DB')
    auth=os.getenv('TROFEU_SUPABASE_AUTH')
    parser.add_argument('--password',default=os.getenv('TROFEU_TEST_PASSWORD'))
    args=parser.parse_args()
    if bool(args.db)==bool(pg):
        parser.error('Configura un fichero --db o TROFEU_SUPABASE_DB.')
    if args.integrated and not (pg and auth):
        parser.error('La integración requiere PostgreSQL y Supabase Auth.')
    for url, schemes in ((pg,('postgres','postgresql')),(auth,('http',))):
        if args.integrated and url and urlsplit(url).hostname not in ('127.0.0.1','localhost'):
            from urllib.parse import parse_qs
            verified_db=url==pg and parse_qs(urlsplit(url).query).get('sslmode')==['verify-full']
            hosted_auth=url==auth and urlsplit(url).scheme=='https' and urlsplit(url).hostname.endswith('.supabase.co') and urlsplit(url).path=='/auth/v1'
            if not (verified_db or hosted_auth):
                parser.error('Exige TLS verificado para PostgreSQL y una URL Supabase Auth HTTPS.')
            continue
        if url and (urlsplit(url).scheme not in schemes or urlsplit(url).hostname not in ('127.0.0.1','localhost')):
            parser.error('Esta versión solo admite servicios Supabase locales e independientes.')
    if args.preview_origin:
        origin=urlsplit(args.preview_origin)
        if origin.scheme!='https' or not origin.hostname or origin.username or origin.path or origin.query or origin.fragment:
            parser.error('Indica el origen HTTPS exacto del portal.')
    if args.bind!='127.0.0.1' and not args.preview_origin:
        parser.error('El acceso fuera de loopback requiere un origen de portal configurado.')
    if not auth and (not args.password or len(args.password)<10):
        parser.error('La contraseña de pruebas debe tener al menos 10 caracteres.')
    if args.db:
        args.db.parent.mkdir(parents=True,exist_ok=True)
    with App((args.bind,args.port),pg or args.db,args.password,args.preview_origin,auth,args.integrated,os.getenv('TROFEU_SUPABASE_KEY')) as app:
        print(f'Pruebas aisladas en http://127.0.0.1:{app.server_port}',flush=True)
        app.serve_forever()

if __name__=='__main__':
    main()
