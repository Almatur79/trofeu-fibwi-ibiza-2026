"""Pruebas funcionales HTTP del sistema aislado."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request,urlopen

from openpyxl import load_workbook
from modelo import BASE, MATCHES, LENGTH, conflict_report
from servidor import App

class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.app=App(('127.0.0.1',0),Path(self.dir.name)/'tests.db','test-password-123')
        threading.Thread(target=self.app.serve_forever,daemon=True).start()
        self.addCleanup(self.app.server_close)
        self.addCleanup(self.app.shutdown)
        self.admin=self.login('admin')
        self.superadmin=self.login('superadmin')
        self.operator=self.login('campo')

    def request(self,path,token=None,body=None,expect=200,extra=None):
        headers=dict(extra or {})
        if token:
            headers['Authorization']='Bearer '+token
        if body is not None:
            headers['Content-Type']='application/json'
        req=Request(f'http://127.0.0.1:{self.app.server_port}'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            res=urlopen(req,timeout=40)
        except HTTPError as exc:
            res=exc
        with res:
            payload=res.read()
            self.assertIn(res.status,expect if isinstance(expect,tuple) else (expect,),payload[:400])
            return json.loads(payload) if payload and 'json' in res.headers.get('Content-Type','') else payload

    def login(self,role):
        return self.request('/sandbox/auth/v1/token',body={'email':role+'@trofeu.test','password':'test-password-123'})['access_token']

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
        self.assertEqual(check['Calendario general'].max_row,147)
        check.close()
        self.update('shift',minutes=30,filters={'day':2})
        self.assertEqual(self.request('/sandbox/rest/v1/matches'),after)
        self.request('/sandbox/auth/v1/logout',self.admin,{},204)
        self.request('/api/planificador/state',self.admin,expect=401)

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

    def test_delays_30_60_120_lock_restore_and_history(self):
        first=self.state()
        target=next(i for i,row in first['book'].items() if row[0]//1440==2)
        self.update('lock',match=target)
        for n in (30,60,120):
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
