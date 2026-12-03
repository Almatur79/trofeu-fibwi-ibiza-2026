"""Pruebas funcionales HTTP del sistema aislado."""
import json
import os
from urllib.parse import urlsplit
import tempfile
import threading
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request,urlopen

from openpyxl import load_workbook
from modelo import BASE, MATCHES, LENGTH, POSSIBLE, conflict_report, is_closed
from servidor import App, connect, init

class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        pg=os.getenv('TROFEU_TEST_PG')
        auth=os.getenv('TROFEU_TEST_AUTH')
        if pg:
            target=urlsplit(pg)
            if target.hostname!='127.0.0.1' or target.port!=55432 or target.path!='/trofeu_pruebas':
                raise ValueError('La suite requiere la base local desechable trofeu_pruebas.')
            if auth!='http://127.0.0.1:55999':
                raise ValueError('La suite requiere el Supabase Auth local.')
            init(pg)
            with connect(pg) as db:
                db.execute('truncate workspace,scores,official,history,players,match_events,published_versions,revoked_tokens,field_assignments')
                db.execute("insert into field_assignments values ('campo@trofeu.test','rafel-1')")
        self.app=App(('127.0.0.1',0),pg or Path(self.dir.name)/'tests.db','test-password-123',auth_url=auth)
        threading.Thread(target=self.app.serve_forever,daemon=True).start()
        self.addCleanup(self.app.server_close)
        self.addCleanup(self.app.shutdown)
        self.admin=self.login('admin')
        self.superadmin=self.login('superadmin')
        self.operator=self.login('campo')

    def request(self,path,token=None,body=None,expect=200,extra=None,method=None):
        headers=dict(extra or {})
        if token:
            headers['Authorization']='Bearer '+token
        if body is not None:
            headers['Content-Type']='application/json'
        req=Request(f'http://127.0.0.1:{self.app.server_port}'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
        try:
            res=urlopen(req,timeout=40)
        except HTTPError as exc:
            res=exc
        with res:
            payload=res.read()
            self.assertIn(res.status,expect if isinstance(expect,tuple) else (expect,),payload[:400])
            return json.loads(payload) if payload and 'json' in res.headers.get('Content-Type','') else payload

    def login(self,role):
        return self.request('/sandbox/auth/v1/token',body={'email':role+'@trofeu.test','password':os.getenv(role.upper()+'_PASSWORD','test-password-123')})['access_token']

    def state(self,token=None):
        return self.request('/api/planificador/state',token or self.admin)

    def update(self,action,expect=200,token=None,revision=None,**kwargs):
        return self.request('/api/planificador/change',token or self.admin,
                            {'action':action,'revision':self.state()['revision'] if revision is None else revision,**kwargs},expect)

    def errors(self,state):
        return [v['code'] for v in state['conflicts'] if v['severity']=='error']

    def test_isolation_confirmation_export_and_revocation(self):
        before=self.request('/sandbox/rest/v1/matches')
        self.assertTrue(all(not row['kickoff_at'] for row in before))
        for table,count in (('teams',51),('categories',6),('venues',6)):
            self.assertEqual(len(self.request('/sandbox/rest/v1/'+table)),count)
        state=self.state()
        self.assertEqual(len(state['book']),146)
        self.assertFalse(self.errors(state))
        self.update('publish',expect=400)
        self.update('publish',confirm=True,token=self.superadmin)
        after=self.request('/sandbox/rest/v1/matches')
        self.assertTrue(all(row['kickoff_at'] for row in after))
        blob=self.request('/api/planificador/excel',self.admin)
        f=Path(self.dir.name)/'test.xlsx';f.write_bytes(blob)
        check=load_workbook(f,read_only=True)
        self.assertEqual(check['Calendario'].max_row,147)
        self.assertEqual(check['Por campo'].max_row,147)
        check.close()
        self.update('shift',minutes=30,filters={'day':2})
        self.assertEqual(self.request('/sandbox/rest/v1/matches'),after)
        second_device=self.login('admin')
        self.request('/sandbox/auth/v1/logout',self.admin,{},204)
        self.request('/api/planificador/state',self.admin,expect=401)
        self.assertEqual(self.state(second_device)['book'],self.state(self.superadmin)['book'])

    def test_roles_revision_origin_and_validation(self):
        self.request('/api/planificador/state',expect=401)
        self.request('/api/planificador/state','x'*32,expect=401)
        operator=self.state(self.operator)
        self.assertFalse(operator['edit'])
        self.assertTrue(operator['book'])
        self.assertTrue(all(r[2:]==['rafel',1] for r in operator['book'].values()))
        self.update('publish',expect=403,token=self.operator,confirm=True)
        for action,args in [('lock',{'match':next(iter(MATCHES))}),('shift',{'minutes':30,'filters':{'day':2}}),
                            ('move',{}),('undo',{}),('repair',{})]:
            self.update(action,expect=403,token=self.operator,**args)
        self.request('/api/planificador/excel',self.operator,expect=403)
        self.request('/api/planificador/change',self.admin,{'action':'undo','revision':0},403,{'Origin':'https://otro.test'})
        locked=self.update('lock',match=next(iter(MATCHES)))
        self.update('undo',expect=409,revision=0)
        self.assertTrue(locked['locks'])
        self.update('move',expect=422,match=locked['locks'][0],time=900,site='putxet',pitch=1)
        self.update('move',expect=422,match=[],time={},site='putxet',pitch=1)
        self.update('shift',expect=422,minutes=30,filters={})
        self.assertEqual(self.state()['revision'],locked['revision'])

    def test_delays_15_30_60_90_120_lock_restore_and_history(self):
        first=self.state()
        target=next(i for i,row in first['book'].items() if row[0]//1440==2)
        self.update('lock',match=target)
        for n in (15,30,60,90,120):
            shifted=self.update('shift',minutes=n,filters={'day':2})
            self.assertEqual(shifted['book'][target],first['book'][target])
            self.assertTrue(any(row[0]==first['book'][i][0]+n for i,row in shifted['book'].items()))
            self.assertTrue(self.errors(shifted))
            self.update('publish',expect=422,confirm=True)
            self.assertEqual(self.update('undo')['book'],first['book'])
        self.assertEqual(self.update('undo')['locks'],[])

    def test_concurrent_revision_commits_once(self):
        target=next(iter(MATCHES))
        body={'action':'lock','match':target,'revision':0}
        def race(token):
            return self.request('/api/planificador/change',token,body,(200,409))
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses=list(pool.map(race,(self.admin,self.superadmin)))
        self.assertEqual(sum('book' in response for response in responses),1)
        state=self.state()
        self.assertEqual(state['revision'],1)
        self.assertEqual(state['locks'],[target])
        self.assertEqual(len(state['history']),1)

    def test_expired_session_cannot_change_calendar(self):
        import time

        if self.app.auth_url:
            self.skipTest('La expiración de GoTrue se prueba con su propio emisor.')
        prior=self.state()
        with self.app.session_lock:
            self.app.sessions[self.admin]['expires']=time.monotonic()-1
        self.request('/api/planificador/change',self.admin,{'action':'lock','match':next(iter(MATCHES)),
                     'revision':prior['revision']},401)
        self.assertEqual(self.state(self.superadmin)['revision'],prior['revision'])

    def test_field_change_swap_and_mixed_pitch(self):
        initial=self.state()['book']
        large=next(i for i,r in initial.items() if r[3]==0 and r[2]=='putxet')
        small=next(i for i,r in initial.items() if r[3]>0)
        t,_,v,_=initial[large]
        changed=self.update('move',match=small,time=t,site=v,pitch=2)
        self.assertIn('overlap',self.errors(changed))
        self.update('undo')
        changed=self.update('swap',first=large,second=small)
        self.assertEqual(changed['book'][large],initial[small])
        self.assertIn('format',self.errors(changed))
        self.assertEqual(self.update('undo')['book'],initial)

    def test_half_pitch_closure_blocks_f11_not_other_half(self):
        closure={'site':'putxet','pitch':1,'start':900,'end':1000}
        self.assertTrue(is_closed('putxet',0,920,970,closure))
        self.assertTrue(is_closed('putxet',1,920,970,closure))
        self.assertFalse(is_closed('putxet',2,920,970,closure))

    def test_special_teams_in_possible_knockouts(self):
        base=BASE['partidos']
        cide=next(i for i,m in MATCHES.items() if m['phase']!='group' and 'u11-03' in POSSIBLE[i])
        cad=next(i for i,m in MATCHES.items() if m['phase']!='group' and 'cad-02' in POSSIBLE[i])
        genova=next(i for i,m in MATCHES.items() if m['phase']!='group' and 'u11-02' in POSSIBLE[i])
        changed={**base,cide:(2*1440+930,4,*base[cide][2:])}
        changed[cad]=(changed[genova][0],*base[cad][1:])
        issues=conflict_report(changed,[])
        self.assertTrue(any(x['code']=='cide' and cide in x['matches'] for x in issues))
        self.assertTrue(any(x['code']=='genova' and set(x['matches'])=={cad,genova} for x in issues))

    def test_tied_group_requires_official_order(self):
        self.update('publish',confirm=True)
        members=set()
        c,g=next((m['category_id'],m['group_name']) for m in MATCHES.values() if m['phase']=='group')
        rev=self.state()['revision']
        for m in MATCHES.values():
            if m['phase']=='group' and (m['category_id'],m['group_name'])==(c,g):
                members.update((m['home_team_id'],m['away_team_id']))
                self.request('/api/planificador/score',self.admin,{'match':m['id'],'revision':rev,
                             'score':{'status':'finished','home_score':0,'away_score':0}})
                rev+=1
        state=self.request('/api/planificador/competition',self.admin)
        group=next(d for d in state['groups'] if (d['category'],d['group'])==(c,g))
        self.assertTrue(group['complete'] and all(row['unresolved'] for row in group['rows']))
        sides=[(m,side) for m in state['matches'] for side in ('home','away')
               if m['category_id']==c and m[side+'_source']=='1'+g]
        self.assertTrue(sides)
        self.assertTrue(all(m[side+'_team_id'] is None for m,side in sides))
        path='/sandbox/rest/v1/rpc/confirm_group_qualification'
        ids=sorted(members,reverse=True)
        data={'p_category_id':c,'p_group_name':g,'p_team_ids':ids}
        self.request(path,self.operator,data,403)
        self.request(path,self.admin,{**data,'p_team_ids':ids[:-1]},422)
        self.assertTrue(self.request(path,self.admin,data))
        state=self.request('/api/planificador/competition',self.admin)
        rows={m['id']:m for m in state['matches']}
        self.assertTrue(all(rows[m['id']][side+'_team_id']==ids[0] for m,side in sides))

    def test_superadmin_manages_field_assignments(self):
        self.update('publish',confirm=True)
        rows=self.request('/sandbox/rest/v1/matches')
        match=next(m for m in rows if m['phase']=='group' and m['pitch_id']!='rafel-1')
        path='/sandbox/rest/v1/rpc/'
        body={'user_id':'campo@trofeu.test','pitch_id':match['pitch_id'],'grant':True}
        can={'p_match_id':match['id']}
        self.assertFalse(self.request(path+'can_manage_match',self.operator,can))
        self.request(path+'update_test_field_assignment',self.admin,body,403)
        self.request(path+'update_test_field_assignment',self.operator,body,403)
        self.request(path+'update_test_field_assignment',self.superadmin,body)
        self.assertTrue(self.request(path+'can_manage_match',self.operator,can))
        self.assertIn(match['id'],self.state(self.operator)['book'])
        self.request(path+'update_test_field_assignment',self.superadmin,{**body,'grant':False})
        self.assertFalse(self.request(path+'can_manage_match',self.operator,can))
        self.assertNotIn(match['id'],self.state(self.operator)['book'])

    def test_event_log_field_scope_and_retry(self):
        self.update('publish',confirm=True)
        rows=self.request('/sandbox/rest/v1/matches')
        allowed=next(m for m in rows if m['phase']=='group' and m['pitch_id']=='rafel-1')
        other=next(m for m in rows if m['phase']=='group' and m['pitch_id']!='rafel-1')
        path='/sandbox/rest/v1/rpc/'
        def status(match,status,expect=200,stamp=None):
            if stamp is None:
                [latest]=self.request('/sandbox/rest/v1/matches?id=eq.'+match)
                stamp=latest['updated_at']
            return self.request(path+'operator_match_status',self.operator,
                                {'p_match_id':match,'p_status':status,'p_updated_at':stamp},expect)
        self.assertFalse(self.request(path+'can_manage_match',self.operator,{'p_match_id':other['id']}))
        status(other['id'],'live',403)
        status(allowed['id'],'finished',422)
        status(allowed['id'],'live')
        team=allowed['home_team_id']
        record='/sandbox/rest/v1/players'
        self.request(record,self.operator,{'team_id':team,'shirt_number':9},403)
        player=self.request(record,self.admin,{'team_id':team,'shirt_number':9},201)
        self.assertEqual(player['full_name'],'Dorsal 9')
        def event(key,kind,expect=201,mid=None):
            return self.request('/sandbox/rest/v1/match_events',self.operator,{
                'match_id':mid or allowed['id'],'team_id':team,'event_type':kind,
                'player_id':player['id'],'request_id':key,'minute':10},expect)
        event('wrong','goal',403,other['id'])
        event('', 'goal',400)
        event('unsupported','otro',422)
        self.request('/sandbox/rest/v1/match_events',self.operator,{'match_id':allowed['id'],
                     'team_id':team,'event_type':'goal','player_id':'plantilla-ajena','request_id':'sin-ficha'},422)
        event('early','second_yellow',422)
        [started]=self.request('/sandbox/rest/v1/matches?id=eq.'+allowed['id'])
        event('goal','goal')
        status(allowed['id'],'finished',409,started['updated_at'])
        event('goal','goal')
        event('goal','own_goal',409)
        self.request('/sandbox/rest/v1/match_events',self.admin,{'match_id':allowed['id'],
                     'team_id':team,'event_type':'goal','player_id':player['id'],'request_id':'goal'},409)
        event('propia','own_goal')
        [observed]=self.request('/sandbox/rest/v1/matches?id=eq.'+allowed['id'])
        self.assertEqual((observed['home_score'],observed['away_score']),(1,1))
        self.request(path+'cancel_match_event',self.operator,{'p_event_id':'propia'})
        event('yellow','yellow_card')
        event('second','second_yellow')
        [revision]=self.request('/sandbox/rest/v1/matches?id=eq.'+allowed['id'])
        self.assertEqual(revision['home_fair_play'],2)
        event('already-expelled','goal',422)
        cancel=path+'cancel_match_event'
        self.request(cancel,self.operator,{'p_event_id':'yellow'},422)
        self.request(cancel,self.operator,{'p_event_id':'second'})
        event('red','red_card')
        self.request(cancel,self.operator,{'p_event_id':'goal'})
        current=status(allowed['id'],'finished')
        self.assertEqual((current['home_score'],current['away_score'],current['home_fair_play']),(0,0,4))
        event('late','goal',422)
        reopen={'p_match_id':allowed['id'],'p_updated_at':current['updated_at']}
        self.request(path+'reopen_match_score',self.operator,reopen,403)
        self.assertEqual(self.request(path+'reopen_match_score',self.admin,reopen)['status'],'live')
        self.request(path+'reopen_match_score',self.admin,reopen,409)
        event('correction','own_goal',422)
        self.request(cancel,self.admin,{'p_event_id':'red'})
        event('correction','goal')
        self.assertEqual(status(allowed['id'],'finished')['home_score'],1)
        self.request('/sandbox/rest/v1/match_events?match_id=eq.'+other['id'],self.operator,expect=403)

    def test_rejects_restoration_errors_and_preserves_a_started_match(self):
        opening=self.state()
        self.update('undo',expect=422)
        self.update('restore',version='0',expect=400)
        self.update('restore',version=9000,expect=404)
        self.assertEqual(opening['revision'],self.state()['revision'])
        self.update('publish',confirm=True)
        match=next(m for m in self.request('/sandbox/rest/v1/matches') if m['phase']=='group')
        mid=match['id']
        time,_,site,pitch=opening['book'][mid]
        self.update('move',match=mid,time=time+1,site=site,pitch=pitch)
        self.request('/sandbox/rest/v1/rpc/operator_match_status',self.admin,{'p_match_id':mid,
                     'p_status':'live','p_updated_at':match['updated_at']})
        locked=self.state()
        self.update('lock',match=mid,expect=422)
        self.update('undo',expect=422)
        self.assertEqual(self.state()['revision'],locked['revision'])
        self.assertEqual(self.state()['book'],locked['book'])
        self.assertEqual(self.state()['history'],locked['history'])

    def test_publication_refuses_valid_but_changed_turn_of_a_started_match(self):
        initial=self.update('publish',confirm=True)
        for mid,(time,window,site,pitch) in initial['book'].items():
            if MATCHES[mid]['phase']!='group':
                continue
            trial={**initial['book'],mid:[time+1,window,site,pitch]}
            if not any(issue['severity']=='error' for issue in conflict_report(trial,[])):
                break
        else:
            self.fail('La prueba necesita un desplazamiento válido de un minuto.')
        changed=self.update('move',match=mid,time=time+1,site=site,pitch=pitch)
        self.assertFalse(self.errors(changed))
        [m]=self.request('/sandbox/rest/v1/matches?id=eq.'+mid)
        self.request('/sandbox/rest/v1/rpc/operator_match_status',self.admin,{'p_match_id':mid,
                     'p_status':'live','p_updated_at':m['updated_at']})
        result=self.update('publish',confirm=True,expect=422)
        self.assertIn('turno publicado',result['message'])
        self.assertEqual(self.state()['versions'],initial['versions'])
        [live]=self.request('/sandbox/rest/v1/matches?id=eq.'+mid)
        self.assertEqual(live['kickoff_at'],m['kickoff_at'])
        self.assertEqual(live['status'],'live')

    def test_parallel_reorganization_request_does_not_replace_work(self):
        current=self.state()
        self.update(None,expect=400)
        with self.app.solver_lock:
            self.update('repair',expect=429)
        self.assertEqual(self.state()['revision'],current['revision'])
        self.assertEqual(self.state()['book'],current['book'])

    def test_score_route_keeps_schedule_and_requires_a_current_revision(self):
        mid=next(i for i,m in MATCHES.items() if m['phase']=='group')
        call='/api/planificador/score'
        score={'status':'finished','home_score':1,'away_score':0}
        self.request(call,self.admin,{'match':mid,'revision':0,'score':score},422)
        self.request(call,self.admin,{'match':'inexistente','revision':0,'score':score},400)
        published=self.update('publish',confirm=True)
        version=published['revision']
        self.request(call,self.admin,{'match':mid,'revision':0,'score':score},409)
        [row]=self.request('/sandbox/rest/v1/matches?id=eq.'+mid)
        url='/sandbox/rest/v1/matches?id=eq.'+mid+'&updated_at=eq.'+row['updated_at'].replace('+','%2B')
        self.request(url,self.admin,{**score,'minutes':15},422,method='PATCH')
        self.request(url,self.admin,{**score,'kickoff_at':'29-12-26 12h'},422,method='PATCH')
        self.request(url,self.admin,{**score,'kickoff_at':'2026-12-29T11:00:00+01:00'},422,method='PATCH')
        self.assertEqual(self.state()['revision'],version)
        saved=self.request(url,self.admin,{**score,'kickoff_at':row['kickoff_at'],'venue':row['venue']},method='PATCH')[0]
        self.assertEqual((saved['home_score'],saved['away_score'],saved['kickoff_at']),(1,0,row['kickoff_at']))

    def test_published_version_can_be_recovered_as_draft(self):
        first=self.update('publish',confirm=True)
        self.update('shift',minutes=30,filters={'day':2})
        restored=self.update('restore',version=first['revision'])
        self.assertEqual(restored['book'],first['book'])
        self.assertEqual(restored['versions'],[first['revision']])
        self.assertFalse(self.errors(restored))
        self.update('publish',confirm=True)
        self.assertEqual(len(self.state()['versions']),2)

    def test_real_candidate_simulates_all_three_days(self):
        self.update('publish',confirm=True)
        a=self.request('/api/planificador/competition',self.admin)
        self.assertEqual(len(a['matches']),146)
        self.assertEqual(sum(m['phase']!='group' and not m['home_team_id'] for m in a['matches']),32)
        day_counts={27:0,28:0,29:0}
        revision=self.state()['revision']
        for mid,(t,_,_,_) in sorted(BASE['partidos'].items(),key=lambda z:z[1][0]):
            m=MATCHES[mid]
            if m['phase']=='group':
                home=m['home_team_id']<m['away_team_id']
                body={'status':'finished','home_score':2 if home else 0,'away_score':0 if home else 2}
            else:
                body={'status':'finished','home_score':1,'away_score':1,'home_penalties':5,'away_penalties':4}
            row=self.request('/api/planificador/score',self.admin,{'match':mid,'score':body,'revision':revision})
            self.assertTrue(row['home_team_id'] and row['away_team_id'])
            self.assertEqual(row['status'],'finished')
            self.assertEqual(row['home_penalties'],None if m['phase']=='group' else 5)
            day_counts[27+t//1440]+=1
            revision+=1
        table=self.request('/api/planificador/competition',self.admin)
        self.assertEqual(len(table['groups']),10)
        self.assertTrue(all(g['complete'] for g in table['groups']))
        self.assertEqual(sum(m['status']=='finished' for m in table['matches']),146)
        finals=[m for m in table['matches'] if m['phase']=='final']
        self.assertEqual(len(finals),6)
        self.assertTrue(all(f['home_team_id']!=f['away_team_id'] and f['home_penalties']==5 for f in finals))
        mid=next(iter(MATCHES))
        self.request('/api/planificador/score',self.operator,{'match':mid,'score':{'status':'finished'},'revision':revision},403)
        self.request('/api/planificador/score',self.admin,{'match':mid,'score':{'status':'finished'},'revision':revision},422)
        self.update('move',expect=422,match=mid,time=900,site='putxet',pitch=0)
        group_match=next(m for m in table['matches'] if m['phase']=='group')
        self.request('/sandbox/rest/v1/rpc/reopen_match_score',self.admin,
                     {'p_match_id':group_match['id'],'p_updated_at':group_match['updated_at']},422)
        print('Simulación completa:',day_counts,'10 grupos, 32 cruces y 6 finales',flush=True)

    def test_venue_closure_and_repair(self):
        current=self.state()
        initial=current['book']
        # A first-minute closure on a working pitch leaves room to reassign
        # at least one nearby fixture while respecting the full validator.
        mid=min((i for i,r in initial.items() if r[2]=='rafel'),key=lambda i:initial[i][0])
        t,_,site,_=initial[mid]
        closed=self.update('closure',site=site,start=t,end=t+1)
        self.assertIn('closed',self.errors(closed))
        self.update('lock',match=mid)
        self.update('repair',expect=422)
        self.assertEqual(self.state()['book'],initial)
        self.update('undo')
        amended=self.update('repair')
        self.assertFalse(self.errors(amended))
        self.assertNotEqual(amended['book'],initial)
        self.assertEqual(self.update('undo')['book'],initial)
        full=self.update('closure',site=site,start=t//1440*1440,end=(t//1440+1)*1440)
        self.assertIn('closed',self.errors(full))
        self.update('publish',expect=422,confirm=True)
        repair=self.update('repair',expect=(200,422))
        if 'book' in repair:
            self.assertFalse(self.errors(repair))
            self.assertFalse(any(r[2]==site and r[0]//1440==t//1440 for r in repair['book'].values()))
        else:
            self.assertEqual(self.state()['book'],initial)
        opened=self.update('reopen',index=1)
        self.assertEqual(len(opened['closures']),1)

if __name__=='__main__':
    unittest.main()
