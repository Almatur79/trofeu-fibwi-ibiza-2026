"""Loopback-only HTTP/PG rehearsal for a derived 143-match inventory."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import base64
from io import BytesIO
import json
import re
import secrets
from pathlib import Path
import sys
import threading
from urllib.parse import quote
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image
import psycopg
from psycopg import sql

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'planificador'),str(ROOT/'planificador/fiabilidad')]
import alojado
import oraculo
from modelo import BASE, MATCHES, rest_rows
from servidor import ApiError, App, Handler

DSN_PREFIX='postgresql://postgres@127.0.0.1:55432/'
RPC='/sandbox/rest/v1/rpc/'
ROLES=('superadmin','admin','competition','field_operator','communication','advertising')


def run(database):
    dsn=DSN_PREFIX+database
    users={role:str(uuid4()) for role in (*ROLES,'second_field')}
    removed=set([mid for mid,row in MATCHES.items() if row['phase']=='consolation'][:3])
    assert len(removed)==3
    assert all(src not in {'W:'+i for i in removed}|{'L:'+i for i in removed}
               for row in MATCHES.values() for src in (row['home_source'],row['away_source']))
    book={mid:slot for mid,slot in BASE['partidos'].items() if mid not in removed}
    login='trofeu_cert_deporte_'+secrets.token_hex(5)
    password=secrets.token_urlsafe(27)
    worker_dsn=f'postgresql://{login}:{quote(password,safe="")}@127.0.0.1:55432/{database}'
    with psycopg.connect(dsn) as db:
        assert db.execute('select count(*) from public.matches').fetchone()[0]==146
        db.execute(sql.SQL('create role {} login password {}').format(sql.Identifier(login),sql.Literal(password)))
        db.execute(sql.SQL('grant trofeu_worker to {}').format(sql.Identifier(login)))
        assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()[0]==0
        db.execute('delete from public.matches where id=any(%s)',(list(removed),))
        for row in rest_rows('matches',BASE['partidos']):
            if row['id'] not in removed:
                db.execute('update public.matches set kickoff_at=%s,pitch_id=%s,venue=%s where id=%s',
                           (row['kickoff_at'],alojado.hosted_pitch(row['pitch_id']),row['venue'],row['id']))
        db.execute('update trofeu_private.workspace set published=%s where id=1',(json.dumps(book),))
        for role,uid in users.items():
            db.execute('insert into auth.users(id) values (%s)',(uid,))
            db.execute('insert into public.user_roles(user_id,role) values (%s,%s)',
                       (uid,'field_operator' if role=='second_field' else role))
        for role,pitch in [('field_operator','rafel1'),('second_field','josep1')]:
            db.execute('insert into public.field_assignments(user_id,pitch_id) values (%s,%s)',(users[role],pitch))

    class LocalIdentityHandler(Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path!='/user' or token not in users:
                raise ApiError(401,'Credencial ficticia inválida.')
            return {'id':users[token]}

        def log_message(self,*args):
            pass

    with App(('127.0.0.1',0),worker_dsn,None,auth_url='http://127.0.0.1:1',integrated=True) as app:
        app.RequestHandlerClass=LocalIdentityHandler
        worker=threading.Thread(target=app.serve_forever,daemon=True)
        worker.start()
        origin=f'http://127.0.0.1:{app.server_port}'

        def call(path,role=None,body=None,expect=200):
            headers={'Authorization':f'Bearer {role}'} if role else {}
            if body is not None:
                headers['Content-Type']='application/json'
            req=Request(origin+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            try:
                reply=urlopen(req,timeout=15)
            except HTTPError as exc:
                reply=exc
            with reply:
                raw=reply.read()
                assert reply.status==expect,(path,role,reply.status,raw[:200])
                return json.loads(raw)

        try:
            snapshot=call('/api/publico')
            assert snapshot['matchCount']==len(snapshot['matches'])==143
            assert not removed & {m['id'] for m in snapshot['matches']}
            assert len(call('/api/planificador/meta','admin')['matches'])==143
            internal=call('/api/planificador/state','admin')
            assert len(internal['book'])==143 and internal['sporting'] and not internal['canPublish'] and not internal['edit']
            for role in ROLES:
                assert call('/sandbox/rest/v1/user_roles',role)[0]['role']==role
            for role in ('communication','advertising'):
                call('/api/planificador/competition',role,expect=403)
            call('/api/organizacion/contenidos','communication')
            call('/api/organizacion/contenidos','advertising')
            call('/api/organizacion/contenidos','admin',expect=403)
            call('/api/organizacion/contenidos','superadmin')
            call('/api/organizacion/contenidos','communication',{'kind':'sponsor'},403)
            call('/api/organizacion/contenidos','advertising',{'kind':'news'},403)
            for role,kind in [('communication','news'),('advertising','sponsor')]:
                item=call('/api/organizacion/contenidos',role,{'kind':kind,'title':'Ensayo ficticio',
                          'body':'Control de permisos','published':False})
                assert item['id']
            assert call('/api/contenidos')==[]
            team=snapshot['teams'][0]['id']
            kits_path='/api/equipaciones?team='+team
            assert call(kits_path)=={'home_kit_url':None,'away_kit_url':None,'revision':None}
            raw=BytesIO()
            Image.new('RGBA',(400,200),(40,55,128,255)).save(raw,'PNG')
            upload={'team':team,'home_kit_url':'data:image/png;base64,'+base64.b64encode(raw.getvalue()).decode(),
                    'away_kit_url':None,'revision':None}
            for role in ('competition','field_operator','communication','advertising'):
                call('/api/equipaciones',role,upload,403)
            call('/api/equipaciones','admin',{**upload,'home_kit_url':'data:image/png;base64,PHN2Zz4='},422)
            saved=call('/api/equipaciones','admin',upload)
            assert saved['home_kit_url'].startswith('data:image/webp;base64,')
            assert saved==call(kits_path)
            call('/api/equipaciones','superadmin',{**upload,'home_kit_url':None},409)
            cleared=call('/api/equipaciones','superadmin',{**upload,'home_kit_url':None,'revision':saved['revision']})
            assert cleared['home_kit_url'] is None and cleared['away_kit_url'] is None
            call('/api/planificador/change','competition',{'action':'publish','confirm':True},409)
            call('/api/planificador/competition','field_operator',expect=403)
            call('/api/planificador/competition',expect=401)
            games=[next(m for m in snapshot['matches'] if m['phase']=='group' and m['pitch_id']==pitch)
                   for pitch in ('rafel-1','josep-1')]
            roles=('field_operator','second_field')

            def status(match,role,value,expected=200):
                return call(RPC+'operator_match_status',role,{'p_match_id':match['id'],'p_status':value,
                            'p_updated_at':match['updated_at']},expected)

            status(games[1],roles[0],'live',403)
            for match,role in zip(games,roles):
                status(match,role,'live')

            def goal(match,role):
                return call(RPC+'operator_add_event',role,{'p_match_id':match['id'],
                            'p_team_id':match['home_team_id'],'p_event_type':'goal','p_minute':5,
                            'p_request_id':'gol-'+match['id']})

            with ThreadPoolExecutor(4) as pool:
                futures=[pool.submit(goal,match,role) for match,role in zip(games*2,roles*2)]
                first,second,repeat_first,repeat_second=[job.result() for job in futures]
            assert first==repeat_first and second==repeat_second
            call('/sandbox/rest/v1/match_events?match_id=eq.'+games[1]['id'],roles[0],expect=403)
            calls={}
            for match,role in zip(games,roles):
                current=call('/sandbox/rest/v1/matches?id=eq.'+match['id'],role)[0]
                assert current['home_score']==1 and current['away_score']==0
                assert len(call('/sandbox/rest/v1/match_events?match_id=eq.'+match['id'],role))==1
                status(match,role,'finished',409)
                status(current,role,'halftime')
                at_break=call('/sandbox/rest/v1/matches?id=eq.'+match['id'],role)[0]
                assert at_break['status']=='halftime'
                status(at_break,role,'live')
                card=call(RPC+'operator_add_event',role,{'p_match_id':match['id'],'p_team_id':match['home_team_id'],
                          'p_event_type':'yellow_card','p_minute':8,'p_request_id':'amarilla-'+match['id']})
                call(RPC+'cancel_match_event',role,{'p_event_id':card['id']})
                current=call('/sandbox/rest/v1/matches?id=eq.'+match['id'],role)[0]
                assert current['home_fair_play']==0 and current['home_score']==1
                status(current,role,'finished')
                calls[match['id']]=(1,0,0,0)
            rev=call('/api/planificador/state','competition')['revision']

            def save(mid,score):
                nonlocal rev
                result=call('/api/planificador/score','competition',{'match':mid,'revision':rev,
                            'score':{'status':'finished',**score}})
                rev+=1
                return result

            for mid,row in MATCHES.items():
                if row['phase']=='group' and mid not in calls:
                    vals=(0,0,0,0) if row['category_id']=='u10' else (
                        (12,0,1,3) if row['home_team_id']<row['away_team_id'] else (0,12,3,1))
                    calls[mid]=vals
                    save(mid,dict(zip(('home_score','away_score','home_fair_play','away_fair_play'),vals)))
            ranking={}
            for group in call('/api/planificador/competition','admin')['groups']:
                key=(group['category'],group['group'])
                tiers,stats=oraculo.rankings(key,calls)
                ranking[key]=[team for tier in tiers for team in sorted(tier)]
                assert group['complete']
                cursor=0
                for tier in tiers:
                    chunk=group['rows'][cursor:cursor+len(tier)]
                    assert {r['team'] for r in chunk}==tier
                    for row in chunk:
                        assert tuple(row[k] for k in ('points','gd','against','fp','played'))==stats[row['team']]
                        assert row['unresolved']==(len(tier)>1)
                    cursor+=len(tier)
                if any(len(tier)>1 for tier in tiers):
                    qualification={'p_category_id':key[0],'p_group_name':key[1],
                                   'p_team_ids':ranking[key],'p_draw_reference':'ENSAYO-143'}
                    call(RPC+'confirm_group_qualification','competition',qualification,403)
                    call(RPC+'confirm_group_qualification','admin',qualification)
                    rev+=1
            winners={}
            for phase in ('semifinal','consolation','final','third_place'):
                for mid,row in MATCHES.items():
                    if mid in removed or row['phase']!=phase:
                        continue
                    def resolve(source):
                        if ':' in source:
                            sign,prev=source.split(':',1)
                            return winners[prev][0 if sign=='W' else 1]
                        return ranking[row['category_id'],source[-1]][int(source[:-1])-1]
                    a,b=[resolve(row[side+'_source']) for side in ('home','away')]
                    if not winners:
                        call('/api/planificador/score','competition',{'match':mid,'revision':rev,
                             'score':{'status':'finished','home_score':1,'away_score':1,
                                      'home_penalties':5,'away_penalties':5}},422)
                    result=save(mid,{'home_score':1,'away_score':1,'home_penalties':4,'away_penalties':5})
                    assert (result['home_team_id'],result['away_team_id'])==(a,b)
                    winners[mid]=(b,a)
            final=call('/api/publico')
            assert final['matchCount']==143 and len(winners)==29
            assert all(row['status']=='finished' for row in final['matches'])
            finished=next(row for row in final['matches'] if row['id']==games[0]['id'])
            correction={'p_match_id':finished['id'],'p_updated_at':finished['updated_at'],
                        'p_reason':'Acta de ensayo ya enlazada con eliminatorias'}
            call(RPC+'reopen_match_score','competition',correction,403)
            call(RPC+'reopen_match_score','admin',correction,422)
            print(json.dumps({'escenario':'derivado de 143, no calendario definitivo','partidos':143,
                             'eliminatorias':29,'grupos':len(ranking),'roles':len(ROLES),'db_role':'trofeu_worker',
                             'actas_simultaneas':2,'goles_persistidos':2,'descansos_y_tarjetas':2,'penaltis_invalidos_rechazados':1,'equipaciones_verificadas':True,'discrepancias':0},ensure_ascii=False))
        finally:
            app.shutdown()
            worker.join()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',default='trofeu_cert_deporte143')
    args=parser.parse_args()
    if not re.fullmatch(r'trofeu_cert_deporte143(?:_[a-z0-9]+)?',args.database):
        parser.error('Se requiere una copia local exclusiva para la certificación de 143.')
    run(args.database)
