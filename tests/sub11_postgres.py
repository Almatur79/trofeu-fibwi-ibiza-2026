"""Loopback-only PostgreSQL/HTTP confirmation for a completely synthetic 140-fixture inventory."""
import json
from pathlib import Path
import sys
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
from servidor import ApiError, App, Handler
from test_sub11_condicional import rehearsal

DSN='postgresql://postgres@127.0.0.1:55432/trofeu_cert_sub11_140'
ROUTE='/api/planificador/confirm-u11-second'


def run():
    fixtures,scores=rehearsal()
    people={role:str(uuid4()) for role in ('admin','competition')}
    with psycopg.connect(DSN) as db:
        assert db.execute('select count(*) from public.matches').fetchone()[0]==146
        assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()[0]==0
        db.execute('delete from public.matches')
        db.execute('delete from public.teams')
        member_rows=sorted({(m[side],m['category_id'],m['group_name']) for m in fixtures.values()
                            if m['phase']=='group' for side in ('home_team_id','away_team_id')})
        for team,cat,group in member_rows:
            db.execute('insert into public.teams(id,category_id,name,group_name) values (%s,%s,%s,%s)',(team,cat,team,group))
        for m in fixtures.values():
            db.execute("""insert into public.matches(id,category_id,phase,group_name,home_team_id,away_team_id,
                home_source,away_source) values (%(id)s,%(category_id)s,%(phase)s,%(group_name)s,
                %(home_team_id)s,%(away_team_id)s,%(home_source)s,%(away_source)s)""",m)
        for mid,result in scores.items():
            db.execute('insert into trofeu_private.scores(id,payload) values (%s,%s)',(mid,json.dumps(result)))
        for role,uid in people.items():
            db.execute('insert into auth.users(id) values (%s)',(uid,))
            db.execute('insert into public.user_roles(user_id,role) values (%s,%s)',(uid,role))

    class LocalIdentity(Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path!='/user' or token not in people:
                raise ApiError(401,'Credencial ficticia inválida.')
            return {'id':people[token]}

        def log_message(self,*args):
            pass

    with App(('127.0.0.1',0),DSN,None,auth_url='http://127.0.0.1:1',integrated=True) as server:
        server.RequestHandlerClass=LocalIdentity
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()

        def call(path,role=None,body=None,expect=200):
            headers={'Authorization':f'Bearer {role}'} if role else {}
            if body is not None:
                headers['Content-Type']='application/json'
            req=Request(f'http://127.0.0.1:{server.server_port}'+path,headers=headers,
                        data=json.dumps(body).encode() if body is not None else None)
            try:
                reply=urlopen(req,timeout=10)
            except HTTPError as exc:
                reply=exc
            with reply:
                raw=reply.read()
                assert reply.status==expect,(path,reply.status,raw[:200])
                return json.loads(raw)

        try:
            snapshot=call('/api/publico')
            assert snapshot['matchCount']==140 and len(snapshot['teams'])==51
            assert snapshot['groups'] and next(g for g in snapshot['groups'] if g['category']=='u11' and g['group']=='C')['complete']
            assert next(m for m in snapshot['matches'] if m['id']=='semi1')['home_team_id'] is None
            expected={
                'A':[('semi1','A1','B1'),('semi2','A2','C1')],
                'B':[('semi1','A1','B2'),('semi2','B1','C1')],
                'C':[('semi1','A1','C2'),('semi2','B1','C1')],
            }
            payload={'group':'A','team':'A2','reference':'ACTA FICTICIA 140','revision':0}
            call(ROUTE,'competition',payload,403)
            call(ROUTE,'admin',{**payload,'team':'A3'},422)
            call(ROUTE,'admin',{**payload,'revision':-1},409)
            for revision,(group,pairs) in enumerate(expected.items()):
                actual=call(ROUTE,'admin',{**payload,'group':group,'team':group+'2','revision':revision})
                assert actual=={'group':group,'team':group+'2'}
                with psycopg.connect(DSN) as db:
                    assert db.execute("select id,home_team_id,away_team_id from public.matches where phase='semifinal' order by id").fetchall()==pairs
            with psycopg.connect(DSN) as db:
                db.execute("update public.matches set status='live' where id='semi1'")
            call(ROUTE,'admin',{**payload,'revision':3},422)
            assert 'ACTA FICTICIA' not in json.dumps(call('/api/publico'))
            print(json.dumps({'partidos_sinteticos':140,'equipos':51,'grupos_sub11':[5,4,4],
                              'ramas_persistidas':['A','B','C'],'rechazos':4}))
        finally:
            server.shutdown()
            thread.join()


if __name__=='__main__':
    run()
