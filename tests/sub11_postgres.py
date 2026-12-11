"""Loopback-only PostgreSQL/HTTP confirmation for a completely synthetic 140-fixture inventory."""
import argparse
import json
import re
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

DB_NAME='trofeu_cert_sub11_coeficientes_torneo'
ROUTE='/api/planificador/confirm-u11-second'


def run(database=DB_NAME):
    if not re.fullmatch(r'trofeu_cert_sub11_[a-z0-9_]+',database):
        raise ValueError('Usa exclusivamente una base local desechable de certificación Sub-11.')
    DSN=f'postgresql://postgres@127.0.0.1:55432/{database}'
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
        db.execute("update trofeu_private.workspace set published='{}' where id=1")
        for mid,result in scores.items():
            if mid!='C1-C2':
                db.execute('insert into trofeu_private.scores(id,payload) values (%s,%s)',(mid,json.dumps(result)))
                db.execute("update public.matches set status='finished',home_score=%s,away_score=%s where id=%s",
                           (result['home_score'],result['away_score'],mid))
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
            assert snapshot['u11Second']['status']=='pending'
            assert next(m for m in snapshot['matches'] if m['id']=='semi1')['home_team_id'] is None
            expected={
                'A':[('semi1','A1','B1'),('semi2','A2','C1')],
                'B':[('semi1','A1','B2'),('semi2','B1','C1')],
                'C':[('semi1','A1','C2'),('semi2','B1','C1')],
            }
            def database_pairs():
                with psycopg.connect(DSN) as db:
                    return db.execute("select id,home_team_id,away_team_id from public.matches where phase='semifinal' order by id").fetchall()

            def finish_last(revision):
                call('/api/planificador/score','competition',{'match':'C1-C2','revision':revision,
                        'score':{'status':'finished','home_score':1,'away_score':0}})
                return call('/api/publico')['u11Second']

            for revision,(group,pairs) in enumerate(expected.items()):
                with psycopg.connect(DSN) as db:
                    if revision:
                        db.execute("delete from trofeu_private.scores where id='C1-C2'")
                        db.execute("update public.matches set status='scheduled',home_score=null,away_score=null where id='C1-C2'")
                    modifications={
                        'A2-A5':(1,0) if group=='A' else (0,1),
                        'B2-B4':(3,0) if group=='B' else (1,0),
                        'C2-C4':(3,0) if group=='C' else (1,0),
                    }
                    for mid,(h,a) in modifications.items():
                        db.execute('update trofeu_private.scores set payload=%s where id=%s',
                                   (json.dumps({'status':'finished','home_score':h,'away_score':a}),mid))
                decision=finish_last(revision)
                assert decision['status']=='automatic' and decision['group']==group
                assert database_pairs()==pairs

            payload={'group':'A','team':'A2','reference':'ACTA FICTICIA 140','revision':3}
            call(ROUTE,'competition',payload,403)
            call(ROUTE,'admin',payload,422)
            call(ROUTE,'admin',{**payload,'revision':-1},409)
            with psycopg.connect(DSN) as db:
                db.execute("delete from trofeu_private.scores where id='C1-C2'")
                db.execute("update public.matches set status='scheduled',home_score=null,away_score=null where id='C1-C2'")
                db.execute('update trofeu_private.scores set payload=%s where id=%s',
                           (json.dumps({'status':'finished','home_score':1,'away_score':0}),'C2-C4'))
            decision=finish_last(3)
            assert decision['status']=='draw_required' and decision['tied']==['B2','C2']
            assert all(a is None and b is None for _,a,b in database_pairs())
            call(ROUTE,'admin',{**payload,'revision':4},422)
            selected={**payload,'revision':4,'group':'B','team':'B2'}
            assert call(ROUTE,'admin',selected)=={'group':'B','team':'B2'}
            assert call(ROUTE,'admin',selected)=={'group':'B','team':'B2'}
            assert database_pairs()==expected['B']
            with psycopg.connect(DSN) as db:
                assert db.execute('select revision from trofeu_private.workspace').fetchone()[0]==5
                db.execute("update public.matches set status='live' where id='semi1'")
            call(ROUTE,'admin',{**selected,'group':'C','team':'C2','revision':5},422)
            with psycopg.connect(DSN) as db:
                db.execute("update public.matches set status='scheduled' where id='semi1'")
            pending=[mid for mid,row in fixtures.items() if row['category_id']!='u11']
            pending+=['semi1','semi2','conso1','conso2','final','bronze']
            for revision,mid in enumerate(pending,5):
                call('/api/planificador/score','competition',{'match':mid,'revision':revision,
                        'score':{'status':'finished','home_score':1,'away_score':0}})
            final=call('/api/publico')
            assert len(final['matches'])==140 and all(row['status']=='finished' for row in final['matches'])
            assert 'ACTA FICTICIA' not in json.dumps(final)
            with psycopg.connect(DSN) as db:
                assert db.execute("select count(*) from public.matches where status='finished'").fetchone()[0]==140
            print(json.dumps({'partidos_sinteticos':140,'partidos_finalizados':140,'equipos':51,'grupos_sub11':[5,4,4],
                              'ramas_automaticas_persistidas':['A','B','C'],'sorteo_idempotente':True,'rechazos':5}))
        finally:
            server.shutdown()
            thread.join()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',default=DB_NAME)
    run(parser.parse_args().database)
