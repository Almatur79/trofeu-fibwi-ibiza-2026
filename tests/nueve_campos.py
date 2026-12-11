"""Nine simultaneous pitches using a fresh, disposable PostgreSQL fixture."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import chain
import json
from pathlib import Path
import secrets
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg
from psycopg import sql

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
import alojado
from modelo import BASE, F11, MATCHES, field_label
from servidor import ApiError, App, Handler

LOCAL_PREFIX='127.0.0.1:55432/'
RPC='/sandbox/rest/v1/rpc/'


def run(database):
    local=LOCAL_PREFIX+database
    lanes=[(site,pitch) for site in ('putxet','rafel','josep','canto') for pitch in (1,2)]+[('antoni',0)]
    actors={}; games=[]; selected=set()
    login='trofeu_campos_'+secrets.token_hex(5)
    password=secrets.token_urlsafe(27)
    with psycopg.connect('postgresql://postgres@'+local) as db:
        assert db.execute('select count(*) from public.matches').fetchone()[0]==146
        assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()[0]==0
        db.execute(sql.SQL('create role {} login password {}').format(sql.Identifier(login),sql.Literal(password)))
        db.execute(sql.SQL('grant trofeu_worker to {}').format(sql.Identifier(login)))
        for venue,pitch in lanes:
            match=next(row for row in MATCHES.values() if row['phase']=='group'
                and (row['category_id'] in F11)==(pitch==0)
                and not (selected & {row['home_team_id'],row['away_team_id']}))
            selected.update((match['home_team_id'],match['away_team_id']))
            field=alojado.hosted_pitch(f'{venue}-{pitch}')
            actor=str(uuid4())
            actors[actor]=actor
            db.execute('insert into auth.users(id) values (%s)',(actor,))
            db.execute("insert into public.user_roles(user_id,role) values (%s,'field_operator')",(actor,))
            db.execute('insert into public.field_assignments(user_id,pitch_id) values (%s,%s)',(actor,field))
            db.execute("""update public.matches set kickoff_at='2026-12-28T10:00:00+01:00',
                          pitch_id=%s,venue=%s where id=%s""",(field,field_label(venue,pitch),match['id']))
            games.append((actor,match['id'],match['home_team_id']))
        db.execute('update trofeu_private.workspace set published=%s where id=1',(json.dumps(BASE['partidos']),))

    class LocalAuth(Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path!='/user' or token not in actors:
                raise ApiError(401,'Sesión de ensayo no válida.')
            return {'id':actors[token]}

        def log_message(self,*args):
            pass

    dsn=f'postgresql://{login}:{password}@{local}'
    with App(('127.0.0.1',0),dsn,None,auth_url='http://127.0.0.1:1',integrated=True) as server:
        server.RequestHandlerClass=LocalAuth
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        origin=f'http://127.0.0.1:{server.server_port}'

        def call(path,actor=None,body=None,expect=200):
            headers={'Authorization':'Bearer '+actor} if actor else {}
            if body is not None:
                headers['Content-Type']='application/json'
            request=Request(origin+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            try:
                reply=urlopen(request,timeout=20)
            except HTTPError as exc:
                reply=exc
            with reply:
                raw=reply.read()
                assert reply.status==expect,(path,reply.status,raw[:200])
                return json.loads(raw)

        def status(game,value,actor=None,expected=200):
            own,mid,_=game
            current=call('/sandbox/rest/v1/matches?id=eq.'+mid,own)[0]
            return call(RPC+'operator_match_status',actor or own,
                        {'p_match_id':mid,'p_status':value,'p_updated_at':current['updated_at']},expected)

        def event(game,kind):
            actor,mid,team=game
            return call(RPC+'operator_add_event',actor,{'p_match_id':mid,'p_team_id':team,
                        'p_event_type':kind,'p_minute':4,'p_request_id':kind+'-'+mid})

        try:
            status(games[0],'live',games[1][0],403)
            began=time.monotonic()
            with ThreadPoolExecutor(18) as pool:
                list(pool.map(lambda game:status(game,'live'),games))
                snapshot=call('/api/publico')
                assert len([r for r in snapshot['matches'] if r['status']=='live'])==9
                replay=list(pool.map(lambda game:event(game,'goal'),chain(games,games)))
                assert replay[:9]==replay[9:]
                cards=list(pool.map(lambda game:event(game,'yellow_card'),chain(games,games)))
                assert cards[:9]==cards[9:]
                list(pool.map(lambda game:status(game,'halftime'),games))
                assert len([r for r in call('/api/publico')['matches'] if r['status']=='halftime'])==9
                list(pool.map(lambda game:status(game,'live'),games))
                list(pool.map(lambda game:status(game,'finished'),games))
            finished=[r for r in call('/api/publico')['matches'] if r['status']=='finished']
            assert len(finished)==9 and all(r['home_score']==1 and r['away_score']==0 and r['home_fair_play']==1 for r in finished)
            with psycopg.connect(dsn) as db:
                assert db.execute("select count(*) from public.match_events where event_type='goal'").fetchone()[0]==9
                assert db.execute("select count(*) from public.match_events where event_type='yellow_card'").fetchone()[0]==9
            print(json.dumps({'campos':9,'operadores':9,'envios_gol':18,'goles':9,'envios_tarjeta':18,'tarjetas':9,'cierres':9,
                              'rechazo_campo_ajeno':True,'segundos':round(time.monotonic()-began,2)}))
        finally:
            server.shutdown()
            thread.join()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',choices=('trofeu_cert_nueve_campos','trofeu_cert_nueve_campos_final','trofeu_cert_nueve_campos_cierre'),default='trofeu_cert_nueve_campos')
    run(parser.parse_args().database)
