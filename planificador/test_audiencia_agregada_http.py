"""HTTP regression on disposable local SQLite and loopback gateway only."""
from datetime import datetime,timedelta,timezone
import json,os,socket,subprocess,threading,time,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode
from unittest.mock import patch
from servidor import App,Handler,ApiError

class LocalRoles(Handler):
    def authenticate(self):
        role={'Bearer fixture-admin':'admin','Bearer fixture-operator':'field_operator'}.get(self.headers.get('Authorization'))
        if not role:raise ApiError(401,'Synthetic fixture authentication')
        return {'role':role,'id':'fixture'},None
    def log_message(self,*args):pass

FIXTURE_HOST='audience-fixture.onrender.com'
FIXTURE_ORIGIN='https://'+FIXTURE_HOST

class AggregateHTTPTests(unittest.TestCase):
    def setUp(self):
        if os.getenv('AUDIENCE_HTTP_FIXTURE')!='1':self.skipTest('explicit local fixture required')
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.now=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
        self.bounds={'start':self.now.isoformat(),'end':(self.now+timedelta(days=1)).isoformat()}

    def request(self,origin,path,body=None,headers=None):
        h=dict(headers or {})
        if body is not None:h['Content-Type']='application/json'
        req=Request(origin+path,data=None if body is None else json.dumps(body).encode(),headers=h)
        try:reply=urlopen(req,timeout=5)
        except HTTPError as exc:reply=exc
        with reply:return reply.status,reply.read()

    def start(self,enabled):
        with patch.dict(os.environ,{'TROFEU_AUDIENCIA_AGREGADA':'on' if enabled else 'off','TROFEU_AUDIENCIA_AGREGADA_DB':str(Path(self.temp.name)/'aud.sqlite')}):
            app=App(('127.0.0.1',0),Path(self.temp.name)/'sports.sqlite','synthetic-password-never-use',preview_origin=FIXTURE_ORIGIN)
        app.RequestHandlerClass=LocalRoles
        thread=threading.Thread(target=app.serve_forever,daemon=True);thread.start()
        def close():app.shutdown();thread.join(timeout=3);app.server_close()
        self.addCleanup(close)
        return app,f'http://127.0.0.1:{app.server_port}'

    def report(self,origin,channel='public',role='admin'):
        params=urlencode({**self.bounds,'channel':channel})
        headers={'Authorization':'Bearer fixture-'+role} if role else {}
        return self.request(origin,'/api/organizacion/audiencia?'+params,headers=headers)

    def test_feature_disabled_by_default(self):
        app,origin=self.start(False)
        self.assertIn(b'window.TROFEU_AUDIENCIA_AGREGADA=false',self.request(origin,'/')[1]);self.assertEqual(self.request(origin,'/api/audiencia/visita',{'page':'home','device':'mobile'})[0],204)
        self.assertEqual(self.report(origin)[0],503);self.assertEqual(self.report(origin,role='operator')[0],403);self.assertEqual(self.report(origin,role=None)[0],401)
        self.assertFalse((Path(self.temp.name)/'aud.sqlite').exists())

    def test_http_and_gateway_public_lane(self):
        app,origin=self.start(True);self.assertIn(b'window.TROFEU_AUDIENCIA_AGREGADA=true',self.request(origin,'/')[1]);valid={'page':'home','device':'mobile'}
        post='/api/audiencia/visita'
        for h in ({'DNT':'1'},{'Sec-GPC':'1'},{'Authorization':'Bearer fixture-admin'}):self.assertEqual(self.request(origin,post,valid,h)[0],204)
        self.assertEqual(self.request(origin,post,{**valid,'visitor':'secret-fixture-id'})[0],204)
        self.assertEqual(self.request(origin,post,valid)[0],204)
        self.assertTrue(app.audience.flush());status,data=self.report(origin,'technical');self.assertEqual(status,200);self.assertEqual(json.loads(data)['visits'],1)
        self.assertEqual(json.loads(self.report(origin)[1])['visits'],0)
        self.assertEqual(self.report(origin,role='operator')[0],403);self.assertEqual(self.report(origin,role=None)[0],401)
        gateway=os.getenv('TROFEU_CERT_PASARELA')
        if not gateway:self.fail('gateway required in integration certification')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        process=subprocess.Popen([gateway,'-listen',f'127.0.0.1:{port}','-backend',f'127.0.0.1:{app.server_port}','-render-private-host',FIXTURE_HOST,'-render-public-view'],env={**os.environ,'PREPROD_INVITATION':'synthetic-fixture-only-not-a-real-invitation'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def stop():
            process.terminate()
            try:process.wait(timeout=3)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
        self.addCleanup(stop)
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.2):break
            except OSError:time.sleep(.05)
        else:self.fail('gateway not ready')
        public=f'http://127.0.0.1:{port}'
        self.assertEqual(self.request(public,post,valid)[0],403)  # mismatched host must remain denied
        public_headers={'Host':FIXTURE_HOST,'Origin':FIXTURE_ORIGIN}
        self.assertEqual(self.request(public,post,valid,{**public_headers,'X-Trofeu-Audience':'technical'})[0],204)
        self.assertTrue(app.audience.flush());result=json.loads(self.report(origin)[1]);self.assertEqual(result['visits'],1);self.assertEqual(result['pages'],{'home':1});self.assertIsNone(result['unique']);self.assertIsNone(result['geography'])
        self.assertEqual(self.request(public,'/api/organizacion/audiencia?'+urlencode(self.bounds),headers={**public_headers,'Authorization':'Bearer fixture-admin'})[0],401)
        self.assertEqual(json.loads(self.report(origin,'technical')[1])['visits'],1)

if __name__=='__main__':unittest.main()
