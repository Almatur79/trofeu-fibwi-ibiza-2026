"""Loopback server for the planner, with isolated storage and test publication."""
import argparse
from datetime import datetime, timezone
import hmac
import hashlib
import json
import logging
import os
import secrets
import sqlite3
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
from acta import EVENT_TYPES, totals
from competicion import SCORE_KEYS, matches_with_results, score_update, standings

LOG=logging.getLogger(__name__)
EDITORS={'admin','superadmin'}
ACTIONS={'move':'Mover partido','swap':'Intercambiar partidos','shift':'Cambio masivo','lock':'Cambiar bloqueo',
         'closure':'Registrar cierre','reopen':'Reabrir instalación','repair':'Reorganizar por incidencia','publish':'Publicar en pruebas'}
INITIAL={'book':BASE['partidos'],'locks':[],'closures':[]}
TEST_ACCOUNTS={'admin@trofeu.test':'admin','superadmin@trofeu.test':'superadmin','campo@trofeu.test':'field_operator'}
FIELD_IDS={r['id'] for r in rest_rows('pitches',None)}
STATIC={'/planner-core.js':('planner-core.js','text/javascript; charset=utf-8'),
        '/planner-ui.js':('planner-ui.js','text/javascript; charset=utf-8'),
        '/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),
        '/planificador/interfaz.js':('planificador/interfaz.js','text/javascript; charset=utf-8'),
        '/planificador/estilos.css':('planificador/estilos.css','text/css; charset=utf-8')}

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
        with psycopg.connect(path,row_factory=dict_row,options='-c search_path=trofeu_private,pg_catalog') as db:
            yield PostgresSession(db)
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
    def __init__(self,addr,path,password,preview_origin=None,auth_url=None):
        super().__init__(addr,Handler)
        self.db_path=path
        self.password=password
        self.preview_origin=preview_origin
        self.auth_url=auth_url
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
        if self.server.auth_url:
            if not token or len(token)>4096:
                raise ApiError(401,'Inicia sesión para continuar.')
            with connect(self.server.db_path) as db:
                if db.execute('select 1 from revoked_tokens where digest=? and expires>?',
                              (hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone():
                    raise ApiError(401,'La sesión ya se ha cerrado.')
            user=self.supabase_auth('/user',token=token)
            email=user.get('email')
            role=TEST_ACCOUNTS.get(email)
            if role is None:
                raise ApiError(403,'La cuenta no pertenece a la organización de pruebas.')
            entry={'id':email,'role':role,'expires':float('inf')}
        else:
            with self.server.session_lock:
                entry=self.server.sessions.get(token)
        if not entry or entry['expires']<time.monotonic():
            raise ApiError(401,'Inicia sesión para continuar.')
        if admin and entry['role'] not in EDITORS:
            raise ApiError(403,'El cambio requiere el rol de administrador.')
        return entry,token

    def supabase_auth(self,path,body=None,token=None):
        headers={'Content-Type':'application/json'}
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
        if self.server.auth_url:
            if not isinstance(email,str) or email not in TEST_ACCOUNTS or not isinstance(pw,str) or len(pw)>500:
                raise ApiError(401,'Credenciales de pruebas inválidas.')
            session=self.supabase_auth('/token?grant_type=password',{'email':email,'password':pw})
            return self.json({k:session[k] for k in ('access_token','token_type','expires_in')}|{'user':{'id':email}})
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

    def competition_state(self):
        self.authenticate(admin=True)
        with connect(self.server.db_path) as db:
            db.execute('begin')
            book,scores,official=self.competition(db)
        rows,groups=matches_with_results(book,scores,official)
        return {'published':book is not None,'matches':list(rows.values()),'groups':list(groups.values())}

    @staticmethod
    def assigned_fields(db,user):
        return {r['pitch_id'] for r in db.execute('select pitch_id from field_assignments where user_id=?',(user['id'],))}

    def can_manage(self,db,user,row):
        return user['role'] in EDITORS or row.get('pitch_id') in self.assigned_fields(db,user)

    def update_assignment(self,body):
        user,_=self.authenticate(admin=True)
        if user['role']!='superadmin':
            raise ApiError(403,'Solo superadministración puede cambiar las asignaciones.')
        target,pitch,grant=(body.get(k) for k in ('user_id','pitch_id','grant'))
        if not isinstance(target,str) or TEST_ACCOUNTS.get(target)!='field_operator' or not isinstance(pitch,str) or pitch not in FIELD_IDS or type(grant) is not bool:
            raise ApiError(422,'Responsable o campo inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            if grant:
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
        if not isinstance(mid,str) or mid not in MATCHES:
            raise ApiError(400,'Partido inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']
            if require_revision and (type(expected) is not int or rev!=expected):
                raise ApiError(409,'Hay una revisión más reciente. Actualiza el borrador.')
            book,scores,official=self.competition(db)
            if book is None:
                raise ApiError(422,'Publica el calendario de pruebas antes de registrar resultados.')
            rows,_=matches_with_results(book,scores,official)
            current=rows[mid]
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
            db.execute('insert into scores values (?,?) on conflict(id) do update set payload=excluded.payload',(mid,json.dumps(payload)))
            db.execute('update workspace set revision=? where id=1',(rev+1,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev+1,user['id'],'Marcador · '+mid))
        return {**current,**payload}

    def event(self,body,cancel=False):
        user,_=self.authenticate()
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            book,scores,official=self.competition(db)
            rows,_=matches_with_results(book,scores,official)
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
            db.execute('update scores set payload=? where id=?',(json.dumps(payload),mid))
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']+1
            db.execute('update workspace set revision=? where id=1',(rev,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev,user['id'],('Anular acta · ' if cancel else 'Acta · ')+mid))
        return item

    def reopen_score(self,mid,expected):
        user,_=self.authenticate(admin=True)
        if not isinstance(mid,str) or mid not in MATCHES:
            raise ApiError(400,'Partido inválido.')
        with connect(self.server.db_path) as db:
            db.execute('begin immediate')
            book,scores,official=self.competition(db)
            row=scores.get(mid)
            if not row or row['updated_at']!=expected:
                raise ApiError(409,'Marcador desactualizado.')
            if row['status']!='finished':
                raise ApiError(422,'El partido debe estar finalizado.')
            fixture=MATCHES[mid]
            for other,result in scores.items():
                target=MATCHES[other]
                if target['category_id']!=fixture['category_id'] or other==mid:
                    continue
                sources=(target['home_source'],target['away_source'])
                depends=(fixture['phase']=='group' and target['phase']!='group') or (
                    'W:'+mid in sources or 'L:'+mid in sources)
                if depends and (result['status']!='scheduled' or result.get('home_score') is not None):
                    raise ApiError(422,'No se puede rectificar una fase si ya ha comenzado un cruce dependiente.')
            if fixture['phase']=='group':
                db.execute('delete from official where id=?',(fixture['category_id']+'-'+fixture['group_name'],))
            payload={**row,'status':'live','home_penalties':None,'away_penalties':None,
                     'updated_at':datetime.now(timezone.utc).isoformat()}
            db.execute('update scores set payload=? where id=?',(json.dumps(payload),mid))
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']+1
            db.execute('update workspace set revision=? where id=1',(rev,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',
                       (rev,user['id'],'Reabrir marcador · '+mid))
        return payload

    def add_player(self,body):
        self.authenticate(admin=True)
        team,number,name=(body.get(k) for k in ('team_id','shirt_number','full_name'))
        if not isinstance(team,str) or team not in metadata()['teams'] or type(number) is not int or not 1<=number<=99:
            raise ApiError(422,'Equipo o dorsal inválido.')
        if name is not None and (not isinstance(name,str) or len(name.strip())>100):
            raise ApiError(422,'Nombre inválido.')
        key=f'{team}-{number}'
        player={'id':key,'team_id':team,'shirt_number':number,'full_name':(name or '').strip() or f'Dorsal {number}'}
        with connect(self.server.db_path) as db:
            db.execute('insert into players values (?,?,?) on conflict(id) do update set payload=excluded.payload',(key,team,json.dumps(player)))
        return player

    def qualification_rpc(self,action,body):
        user,_=self.authenticate(admin=True)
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
            _,scores,official=self.competition(db)
            table=standings(c,g,scores,official)
            expected={r['team'] for r in table['rows']}
            if not table['complete'] or len(ids)!=len(expected) or set(ids)!=expected:
                raise ApiError(422,'El grupo debe estar completo y el orden incluir todos sus equipos.')
            if any(MATCHES[i]['category_id']==c and MATCHES[i]['phase']!='group' and (r['status']!='scheduled' or r.get('home_score') is not None)
                   for i,r in scores.items()):
                raise ApiError(422,'Hay eliminatorias iniciadas en esta categoría.')
            rev=db.execute('select revision from workspace where id=1').fetchone()['revision']
            db.execute('insert into official values (?,?) on conflict(id) do update set payload=excluded.payload',(c+'-'+g,json.dumps(ids)))
            db.execute('update workspace set revision=? where id=1',(rev+1,))
            db.execute('insert into history(revision,actor,action) values (?,?,?)',(rev+1,user['id'],'Clasificación · '+c+' '+g))
        return True

    def state(self):
        user,_=self.authenticate()
        with connect(self.server.db_path) as db:
            db.execute('begin')
            row=db.execute('select * from workspace where id=1').fetchone()
            public,scores,official=self.competition(db)
            versions=[r['revision'] for r in db.execute('select revision from published_versions order by revision desc limit 30')]
            assigned=self.assigned_fields(db,user) if user['role'] not in EDITORS else set()
            history=[dict(r) for r in db.execute('select revision,actor,action,created from history order by revision desc limit 30')]
        body=json.loads(row['draft'])
        fixed={i for i,r in scores.items() if r['status']!='scheduled' or r.get('home_score') is not None}
        body['locks']=sorted(fixed|set(body['locks']))
        issues=conflict_report(body['book'],body['closures'])
        editor=user['role'] in EDITORS
        if not editor:
            allowed={i for i,(_,_,v,p) in body['book'].items() if field_id(v,p) in assigned}
            body['book']={i:v for i,v in body['book'].items() if i in allowed}
            body['locks']=[i for i in body['locks'] if i in allowed]
            body['closures']=[c for c in body['closures'] if any(field_id(c['site'],p) in assigned
                              for p in (range(3) if c.get('pitch') is None else (c['pitch'],)))]
            issues=[x for x in issues if set(x['matches']) & allowed]
            for x in issues:
                x['matches']=list(set(x['matches']) & allowed)
            history=[]
        return {**body,'role':user['role'],'edit':editor,'history':history,'conflicts':issues,
                'revision':row['revision'],'published':row['published'] is not None,'versions':versions if editor else []}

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
                data=data.replace(b'<script>',tag+b'window.TROFEU_SANDBOX=true</script>'+tag,1)
            return self.send(200,data,mime,nonce=nonce)
        if method=='GET' and path=='/api/planificador/state':
            return self.json(self.state())
        if method=='GET' and path=='/api/planificador/meta':
            self.authenticate()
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
            if action=='update_test_field_assignment':
                return self.json(self.update_assignment(self.body()))
            if action=='reopen_match_score':
                b=self.body()
                return self.json(self.reopen_score(b.get('p_match_id'),b.get('p_updated_at')))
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
                    rows,_=matches_with_results(*self.competition(db))
                    return self.json(isinstance(mid,str) and mid in rows and self.can_manage(db,user,rows[mid]))
        if method=='PATCH' and path=='/sandbox/rest/v1/matches':
            self.authenticate(admin=True)
            query=parse_qs(url.query)
            mid=query.get('id',[''])[0]
            updated=query.get('updated_at',[''])[0]
            if not mid.startswith('eq.') or not updated.startswith('eq.'):
                raise ApiError(400,'Especifica partido y revisión del marcador.')
            return self.json([self.update_score(mid[3:],self.body(),updated[3:])])
        if method=='POST' and path in ('/sandbox/rest/v1/rpc/confirm_group_qualification','/sandbox/rest/v1/rpc/assign_knockout_teams'):
            self.authenticate(admin=True)
            return self.json(self.qualification_rpc(path.rsplit('/',1)[1],self.body()))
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
            if self.server.auth_url:
                self.supabase_auth('/logout?scope=local',{},token)
                now=int(time.time())
                with connect(self.server.db_path) as db:
                    db.execute('delete from revoked_tokens where expires<=?',(now,))
                    db.execute('insert into revoked_tokens values (?,?) on conflict(digest) do nothing',
                               (hashlib.sha256(token.encode()).hexdigest(),now+900))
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
                    rows,_=matches_with_results(*self.competition(db))
                    if table=='match_events':
                        mid=query.get('match_id',[''])[0].removeprefix('eq.')
                        if mid not in rows or not self.can_manage(db,user,rows[mid]):
                            raise ApiError(403,'Partido fuera de tu asignación.')
                        values=db.execute('select payload from match_events where match_id=? order by recorded,id',(mid,))
                    else:
                        value=query.get('team_id',[''])[0]
                        ids=value[4:-1].split(',') if value.startswith('in.(') and value.endswith(')') else [value.removeprefix('eq.')]
                        fields=self.assigned_fields(db,user)
                        allowed={r[k] for r in rows.values() if user['role'] in EDITORS or r['pitch_id'] in fields
                                 for k in ('home_team_id','away_team_id')}
                        all_players=[json.loads(r['payload']) for r in db.execute('select payload from players')]
                        return self.json([p for p in all_players if p['team_id'] in allowed and p['team_id'] in ids])
                    return self.json([json.loads(r['payload']) for r in values])
            with connect(self.server.db_path) as db:
                db.execute('begin')
                public,scores,official=self.competition(db)
                if table in ('categories','teams','venues','pitches'):
                    catalog=[json.loads(r['payload']) for r in
                             db.execute('select payload from catalog where kind=? order by id',(table,))]
            if table=='matches':
                rows=list(matches_with_results(public,scores,official)[0].values())
            elif table=='group_qualifications':
                self.authenticate(admin=True)
                rows=[{'category_id':key.rsplit('-',1)[0],'group_name':key[-1],'position':i,'team_id':team}
                      for key,ids in official.items() for i,team in enumerate(ids,1)]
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
        except (BrokenPipeError,ConnectionResetError):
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
    parser.add_argument('--preview-origin',default=os.getenv('TROFEU_PREVIEW_ORIGIN'))
    parser.add_argument('--bind',default='127.0.0.1')
    pg=os.getenv('TROFEU_SUPABASE_DB')
    auth=os.getenv('TROFEU_SUPABASE_AUTH')
    parser.add_argument('--password',default=os.getenv('TROFEU_TEST_PASSWORD'))
    args=parser.parse_args()
    if bool(args.db)==bool(pg):
        parser.error('Configura un fichero --db o TROFEU_SUPABASE_DB.')
    for url, schemes in ((pg,('postgres','postgresql')),(auth,('http',))):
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
    with App((args.bind,args.port),pg or args.db,args.password,args.preview_origin,auth) as app:
        print(f'Pruebas aisladas en http://127.0.0.1:{app.server_port}',flush=True)
        app.serve_forever()

if __name__=='__main__':
    main()
