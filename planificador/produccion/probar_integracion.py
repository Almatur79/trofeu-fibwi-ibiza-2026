"""End-to-end test against a disposable reconstruction and real local Supabase Auth."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import psycopg

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modelo import BASE, MATCHES

RPC='/sandbox/rest/v1/rpc/'
CHANGE='/api/planificador/change'
STATE='/api/planificador/state'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('secrets',type=Path)
    parser.add_argument('--port',type=int,default=3010)
    parser.add_argument('--away-wins',action='store_true')
    args=parser.parse_args()
    settings=json.loads(args.secrets.read_text())
    target=urlsplit(settings['db'])
    if target.hostname!='127.0.0.1' or target.port!=55432 or target.path not in ('/trofeu_integracion','/trofeu_fiabilidad','/trofeu_fiabilidad_b','/trofeu_cert_integracion'):
        raise ValueError('Usa la reconstrucción desechable local trofeu_integracion.')
    base=f'http://127.0.0.1:{args.port}'
    tokens={}

    def call(path,role=None,body=None,expect=200):
        headers={'Authorization':'Bearer '+tokens[role]} if role else {}
        if body is not None:
            headers['Content-Type']='application/json'
        req=Request(base+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
        try:
            res=urlopen(req,timeout=45)
        except HTTPError as exc:
            res=exc
        with res:
            payload=res.read()
            assert res.status in ((expect,) if isinstance(expect,int) else expect),(path,role,res.status,payload[:400])
            return json.loads(payload) if payload else None

    for role,info in settings['accounts'].items():
        tokens[role]=call('/sandbox/auth/v1/token',body={k:info[k] for k in ('email','password')})['access_token']
    assert len(tokens)==6
    def state(role='admin'): return call(STATE,role)
    def change(action,role='admin',expect=200,**body):
        return call(CHANGE,role,{'action':action,'revision':state(role)['revision'],**body},expect)
    def row(mid): return call('/sandbox/rest/v1/matches?id=eq.'+mid)[0]
    def scalar(sql):
        with psycopg.connect(settings['db']) as db:
            return db.execute(sql).fetchone()[0]

    assert scalar('select count(*) from public.matches where kickoff_at is not null')==0
    assert len(state()['book'])==146
    assert not state('competition')['canPublish']
    for role in ('communication','advertising'):
        call(STATE,role,expect=403)
        call(CHANGE,role,{'action':'move','revision':0},403)
    call(CHANGE,'field_operator',{'action':'move','revision':0},403)
    change('publish','competition',403,confirm=True)
    change('publish',expect=400)
    mid=next(iter(MATCHES))
    context={'action':'lock','match':mid,'revision':state()['revision']}
    with ThreadPoolExecutor(2) as pool:
        responses=list(pool.map(lambda role:call(CHANGE,role,context,(200,409)),('admin','competition')))
    assert sum('book' in t for t in responses)==1
    change('undo','competition')
    first=change('publish',confirm=True)
    assert scalar('select count(*) from public.matches where kickoff_at is not null')==146
    assert first['versions']==[first['revision']]
    # A client disconnects after sending a valid mutation. Re-read state and
    # retry the exact revision to rule out duplicate changes.
    draft={'action':'lock','match':mid,'revision':state()['revision']}
    sock=http.client.HTTPConnection('127.0.0.1',args.port,timeout=5)
    sock.request('POST',CHANGE,body=json.dumps(draft),headers={
        'Content-Type':'application/json','Authorization':'Bearer '+tokens['competition']})
    sock.close()
    retried=call(CHANGE,'competition',draft,(200,409))
    assert mid in state()['locks'], retried
    change('undo','competition')
    assert change('restore','competition',version=first['revision'])['book']==first['book']

    # Publish four content classes with visibility controlled at the API boundary.
    for role,kind in [('communication','news'),('communication','notice'),('advertising','sponsor'),('advertising','advertisement')]:
        path='/api/organizacion/contenidos'
        item={'kind':kind,'title':'Prueba '+kind,'body':'Contenido sintético','published':False}
        denied='advertising' if role=='communication' else 'communication'
        call(path,denied,item,403)
        record=call(path,role,item)
        assert not any(t['id']==record['id'] for t in call('/api/contenidos'))
        call(path,role,{**item,**record,'published':True})
        call(path,role,{**item,**record},409)
    assert len(call('/api/contenidos'))==4
    call('/api/organizacion/contenidos','admin',expect=403)
    account=settings['accounts']['field_operator']['id']
    ass={'user_id':account,'pitch_id':'kiko-0','grant':True}
    call(RPC+'update_test_field_assignment','admin',ass,403)
    call(RPC+'update_test_field_assignment','superadmin',ass)
    assert 'kiko-0' in {x['pitch_id'] for x in call('/sandbox/rest/v1/field_assignments','field_operator')}
    call(RPC+'update_test_field_assignment','superadmin',{**ass,'grant':False})
    roles={'user_id':settings['accounts']['advertising']['id'],'role':'communication','grant':True}
    call('/api/organizacion/roles','admin',roles,403)
    call('/api/organizacion/roles','superadmin',roles)
    call('/api/organizacion/roles','superadmin',{**roles,'grant':False})
    call('/api/organizacion/roles','superadmin',{'user_id':settings['accounts']['superadmin']['id'],
         'role':'superadmin','grant':False},422)

    # Report and repair an incident before any sporting activity.
    day=min(t for t,_,v,p in BASE['partidos'].values() if v=='rafel' and p==1)
    incident={'pitch':'rafel-1','start':day,'end':day+1,'description':'Cierre breve por lluvia'}
    call('/api/organizacion/incidencias','field_operator',{**incident,'pitch':'kiko-0'},403)
    call('/api/organizacion/incidencias','field_operator',incident)
    call('/api/organizacion/incidencias','advertising',expect=403)
    change('closure','competition',site='rafel',start=day,end=day+1)
    repaired=change('repair','competition')
    assert repaired['book']!=first['book'] and not any(i['severity']=='error' for i in repaired['conflicts'])
    change('undo','competition')
    change('undo','competition')
    assert state()['book']==first['book']
    print('Seis roles, agenda atómica, concurrencia, reintento, versiones, anuncios y OR-Tools verificados.',flush=True)

    # Real field acta with a player identifier, cards and audited correction.
    allowed=next(m for m in call('/sandbox/rest/v1/matches') if m['phase']=='group' and m['pitch_id']=='rafel-1')
    blocked=next(m for m in call('/sandbox/rest/v1/matches') if m['phase']=='group' and m['pitch_id']!='rafel-1')
    mid=allowed['id']
    def set_status(fixture,status,expect=200):
        current=row(fixture)
        return call(RPC+'operator_match_status','field_operator',
                    {'p_match_id':fixture,'p_status':status,'p_updated_at':current['updated_at']},expect)
    set_status(blocked['id'],'live',403)
    start_acta={'p_match_id':mid,'p_status':'live','p_updated_at':row(mid)['updated_at']}
    with ThreadPoolExecutor(2) as pool:
        status_results=list(pool.map(lambda role:call(RPC+'operator_match_status',role,start_acta,(200,409)),
                                     ('admin','field_operator')))
    assert sum('status' in payload for payload in status_results)==1
    roster={'team_id':allowed['home_team_id'],'shirt_number':9,'match':mid}
    call('/sandbox/rest/v1/players','field_operator',{**roster,'full_name':'Denegado'},403)
    call('/sandbox/rest/v1/players','field_operator',{**roster,'match':blocked['id']},403)
    player=call('/sandbox/rest/v1/players','field_operator',roster,201)
    def event(key,kind,expect=200):
        return call(RPC+'operator_add_event','field_operator',
            {'p_match_id':mid,'p_team_id':allowed['home_team_id'],'p_player_id':player['id'],
             'p_event_type':kind,'p_request_id':key,'p_minute':10},expect)
    before=row(mid)
    call(RPC+'cancel_match_event','field_operator',{'p_event_id':'inexistente'},403)
    call(RPC+'cancel_match_event','field_operator',{'p_event_id':'inexistente','match_id':blocked['id']},403)
    call(RPC+'cancel_match_event','field_operator',{'p_event_id':'inexistente','match_id':mid},404)
    assert row(mid)==before
    print('Anulación inexistente: 403 sin asignación, 404 en el acta autorizada, sin cambios.',flush=True)
    stale=row(mid)['updated_at']
    event('yellow','yellow_card')
    call(RPC+'operator_match_status','field_operator',
         {'p_match_id':mid,'p_status':'finished','p_updated_at':stale},409)
    event('second','second_yellow')
    event('goal-after-expulsion','goal',422)
    call(RPC+'cancel_match_event','field_operator',{'p_event_id':'second'})
    event('goal','goal')
    event('goal','goal')
    ended=set_status(mid,'finished')
    edit={'p_match_id':mid,'p_updated_at':ended['updated_at'],'p_reason':'Comprobación de anotación duplicada'}
    call(RPC+'reopen_match_score','competition',edit,403)
    call(RPC+'reopen_match_score','admin',edit)
    call(RPC+'cancel_match_event','field_operator',{'p_event_id':'goal'})
    set_status(mid,'finished')
    assert scalar('select count(*) from public.match_events where player_id is not null')==3
    assert scalar('select count(*) from trofeu_private.corrections')==1
    print('Acta del campo, dorsal anónimo, doble amarilla, deduplicación y rectificación auditada verificados.',flush=True)

    checked_group=False
    for fixture,(start,*_) in sorted(BASE['partidos'].items(),key=lambda x:x[1][0]):
        if fixture==mid:
            continue
        m=MATCHES[fixture]
        if m['phase']=='group':
            home=(m['home_team_id']<m['away_team_id'])!=args.away_wins
            score={'status':'finished','home_score':2 if home else 0,'away_score':0 if home else 2}
        else:
            score={'status':'finished','home_score':1,'away_score':1,'home_penalties':4 if args.away_wins else 5,
                   'away_penalties':5 if args.away_wins else 4}
        call('/api/planificador/score','competition',{'match':fixture,'revision':state('competition')['revision'],'score':score})
        if not checked_group and m['phase']=='group':
            g=next((x for x in call('/api/planificador/competition','competition')['groups']
                    if x['complete'] and all(not team['unresolved'] for team in x['rows'])),None)
            if g:
                official={'p_category_id':g['category'],'p_group_name':g['group'],'p_team_ids':[r['team'] for r in g['rows']]}
                call(RPC+'confirm_group_qualification','competition',official,403)
                if target.path.startswith('/trofeu_fiabilidad'):
                    call(RPC+'confirm_group_qualification','admin',
                         {**official,'p_team_ids':official['p_team_ids'][::-1]},422)
                call(RPC+'confirm_group_qualification','admin',official)
                checked_group=True
    assert checked_group and scalar('select count(*) from public.group_qualifications')>0
    assert scalar("select count(*) from public.matches where status='finished'")==146
    assert scalar("select count(*) from public.matches where phase<>'group' and "
                  f"home_penalties={4 if args.away_wins else 5} and away_penalties={5 if args.away_wins else 4}")==32
    assert scalar("select count(*) from public.matches where phase='final' and home_team_id is not null and away_team_id is not null")==6
    finished=row(mid)
    call(RPC+'reopen_match_score','admin',{**edit,'p_updated_at':finished['updated_at']},422)
    if target.path.startswith('/trofeu_fiabilidad'):
        final=next(k for k,m in MATCHES.items() if m['phase']=='final')
        current=row(final)
        resolution={'p_match_id':final,'p_updated_at':current['updated_at'],'cause':'equipacion',
                    'loser':'away','reference':'ACTA-ENSAYO-100'}
        call(RPC+'adjudicate_match','competition',resolution,403)
        call(RPC+'adjudicate_match','admin',{**resolution,'p_updated_at':None},409)
        awarded=call(RPC+'adjudicate_match','admin',resolution)
        assert (awarded['home_score'],awarded['away_score'])==(3,0)
        assert scalar('select count(*) from trofeu_private.corrections')==2
        snapshot=call('/api/publico')
        published=next(m for m in snapshot['matches'] if m['id']==final)
        assert (published['home_score'],published['away_score'])==(3,0)
        assert all('confirmed_by' not in g for g in snapshot['groups'])
    print('146 partidos finalizados en tablas alojadas, 32 cruces por penaltis y seis finales.',flush=True)


if __name__=='__main__':
    main()
