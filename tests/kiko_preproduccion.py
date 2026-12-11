"""Loopback HTTP check for the two Kiko pitches on the disposable SQL rehearsal."""
import json
from pathlib import Path
import secrets
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg
from psycopg import sql

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
from servidor import ApiError, App, Handler

DSN='postgresql://postgres@127.0.0.1:55432/trofeu_cert_kiko_privada'


def run():
    users={role:str(uuid4()) for role in ('superadmin','campo1','campo2')}
    login='trofeu_kiko_'+secrets.token_hex(5)
    password=secrets.token_urlsafe(27)
    with psycopg.connect(DSN) as db:
        db.execute(sql.SQL('create role {} login password {}').format(sql.Identifier(login),sql.Literal(password)))
        db.execute(sql.SQL('grant trofeu_worker to {}').format(sql.Identifier(login)))
        fields=db.execute("select id,active from public.pitches where venue_id='kiko' order by id").fetchall()
        assert fields==[('kiko',False),('kiko1',True),('kiko2',True)]
        for token,uid in users.items():
            db.execute('insert into auth.users(id) values (%s)',(uid,))
            db.execute('insert into public.user_roles(user_id,role) values (%s,%s)',
                       (uid,'superadmin' if token=='superadmin' else 'field_operator'))
        first,second=[r[0] for r in db.execute("""select id from public.matches
            where category_id='u11' and phase='group' and pitch_id is null order by id limit 2""")]
        for mid,pitch in ((first,'kiko1'),(second,'kiko2')):
            db.execute('update public.matches set pitch_id=%s where id=%s',(pitch,mid))

    class LocalAuth(Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path!='/user' or token not in users:
                raise ApiError(401,'Sesión de ensayo no válida.')
            return {'id':users[token]}

        def log_message(self,*args):
            pass

    worker_dsn=DSN.replace('postgres@',f'{login}:{password}@')
    with App(('127.0.0.1',0),worker_dsn,None,auth_url='http://127.0.0.1:1',integrated=True) as server:
        server.RequestHandlerClass=LocalAuth
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def call(path,token=None,body=None,expected=200):
            headers={'Authorization':'Bearer '+token} if token else {}
            if body is not None:
                headers['Content-Type']='application/json'
            req=Request(f'http://127.0.0.1:{server.server_port}'+path,headers=headers,
                        data=None if body is None else json.dumps(body).encode())
            try:
                reply=urlopen(req,timeout=10)
            except HTTPError as exc:
                reply=exc
            with reply:
                content=json.load(reply)
                assert reply.status==expected,(reply.status,content)
                return content
        try:
            rpc='/sandbox/rest/v1/rpc/'
            pitches=call('/api/publico')['pitches']
            assert {p['id'] for p in pitches if p['venue_id']=='kiko' and p['active']}=={'kiko-1','kiko-2'}
            roles=call('/sandbox/rest/v1/pitches')
            assert pitches==roles
            assign=rpc+'update_test_field_assignment'
            call(assign,'superadmin',{'user_id':users['campo1'],'pitch_id':'kiko-0','grant':True},422)
            call(assign,'campo1',{'user_id':users['campo1'],'pitch_id':'kiko-2','grant':True},403)
            for i,(own,foreign) in enumerate(((first,second),(second,first)),1):
                token=f'campo{i}'
                pitch=f'kiko-{i}'
                call(assign,'superadmin',{'user_id':users[token],'pitch_id':pitch,'grant':True})
                assert call('/sandbox/rest/v1/field_assignments',token)==[{'user_id':users[token],'pitch_id':pitch}]
                assert call(rpc+'can_manage_match',token,{'p_match_id':own}) is True
                assert call(rpc+'can_manage_match',token,{'p_match_id':foreign}) is False
                call('/sandbox/rest/v1/match_events?match_id=eq.'+foreign,token,expected=403)
                body=dict(pitch=pitch,start=560,end=600,description='Incidencia ficticia en pista asignada')
                call('/api/organizacion/incidencias',token,body)
                call('/api/organizacion/incidencias',token,{**body,'pitch':f'kiko-{3-i}'},403)
            print('Kiko: catálogo, dos asignaciones, exclusión cruzada de actas e incidencias y F11 inactivo verificados.')
        finally:
            server.shutdown()
            thread.join()


if __name__=='__main__':
    run()
