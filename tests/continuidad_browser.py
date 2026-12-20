from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
from threading import Event, Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
assets=re.compile(r'^/(?:lib|planificador)/[\w/.-]+$')
inventory=json.loads((root/'docs/certificacion/calendario-145/inventario.json').read_text())
category=['u9','u10','u11','u12','infantil','cadete']
snapshot={'categories':[{'id':k} for k in category], 'teams':inventory['equipos'],
          'matches':[{**m,'status':'scheduled','home_score':None,'away_score':None} for m in inventory['partidos']],
          'venues':[], 'pitches':[], 'groups':[], 'matchCount':145}
html=(root/'index.html').read_text().replace('<script>','<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;',1)
calls=[]
mode='valid'
match=next(m for m in snapshot['matches'] if m['phase']=='group')
match.update(status='live',scoring_mode='events',updated_at='2026-12-27T09:00:00Z',home_score=0,away_score=0)
events=set()
attempts=[]
release_write=Event()

class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def output(self,status,body=b'',media='application/json',headers=()):
        self.send_response(status)
        self.send_header('Content-Type',media)
        self.send_header('Content-Length',str(len(body)))
        for key,value in headers: self.send_header(key,value)
        self.end_headers()
        if body: self.wfile.write(body)
    def send_json(self,value,status=200):
        self.output(status,json.dumps(value).encode())
    def do_POST(self):
        path=urlsplit(self.path).path
        if path.startswith('/sandbox/auth/v1/token'):
            self.send_json({'access_token':'ficticio','user':{'id':'campo-ensayo'}}); return
        if path.endswith('/can_manage_match'):
            self.send_json(True); return
        if path.endswith('/operator_add_event'):
            body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            key=body['p_request_id'];attempts.append(key);events.add(key)
            if len(attempts)==1:
                assert release_write.wait(20), 'El navegador no liberó el guardado simulado.'
                self.send_json({'message':'Respuesta perdida en ensayo'},503); return
            self.send_json({'id':key}); return
        self.send_json({},404)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/':
            self.output(200,html.encode(),'text/html'); return
        if path=='/api/publico':
            tag=self.headers.get('If-None-Match')
            calls.append(tag)
            if mode=='outage':
                self.output(503,headers=(('Retry-After','5'),)); return
            headers=(('ETag','W/"fixture"'),('X-Trofeu-Snapshot-Age','2'))
            self.output(304 if tag else 200,b'' if tag else json.dumps(snapshot).encode(),headers=headers); return
        if path.endswith('/user_roles'):
            self.send_json([{'role':'field_operator'}]); return
        if path.endswith('/field_assignments'):
            self.send_json([{'pitch_id':match['pitch_id']}]); return
        if path.endswith('/matches'):
            self.send_json([match]); return
        if path.endswith('/match_events') or path.endswith('/players'):
            self.send_json([]); return
        if path in ('/planner-core.js','/planner-ui.js') or assets.fullmatch(path):
            file=root/path[1:]
            if file.is_file():
                media='text/css' if path.endswith('.css') else 'text/javascript'
                self.output(200,file.read_bytes(),media); return
        self.output(404,b'{}')

with ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        webkit=os.environ.get('TROFEU_BROWSER')=='webkit'
        browser=pw.webkit.launch() if webkit else pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844})
        page.clock.install()
        page.goto(f'http://127.0.0.1:{server.server_port}')
        page.wait_for_function("document.querySelector('#connection-status')?.textContent.includes('Última actualización')")
        assert page.locator('#total-matches').text_content()=='145'
        for lang,label in [('ca','Darrera actualització'),('en','Last updated'),('pt','Última atualização'),('uz','Oxirgi yangilanish'),('es','Última actualización')]:
            page.locator('#language').evaluate('(select, lang)=>{select.value=lang;select.dispatchEvent(new Event("change"))}',lang)
            assert label in page.locator('#connection-status').text_content()
        mode='outage'
        page.clock.fast_forward(31000)
        page.wait_for_function("document.querySelector('#connection-status').textContent.includes('Se conserva la última copia')")
        assert page.locator('#total-matches').text_content()=='145'
        assert 'Última actualización' in page.locator('#connection-status').text_content()
        mode='valid'
        page.clock.fast_forward(31000)
        page.wait_for_function("!document.querySelector('#connection-status').textContent.includes('Sin conexión')")
        assert calls==[None,'W/"fixture"','W/"fixture"'],calls
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.locator('.welcome-enter').click()
        page.evaluate('openPage(11)')
        page.locator('input[type=email]').fill('campo@ensayo.test')
        page.get_by_label('Contraseña',exact=True).fill('clave-ficticia')
        page.get_by_role('button',name='Iniciar sesión',exact=True).click()
        pick=page.get_by_label('Partido de mi campo')
        pick.select_option(match['id'])
        page.on('dialog',lambda dialog:dialog.accept())
        goal=page.get_by_role('button',name='⚽ Gol',exact=True).first
        goal.click()
        writing=page.get_by_role('button',name='Guardando el acta…',exact=True)
        writing.wait_for()
        assert writing.is_disabled()
        page.get_by_text('Acta · Guardando el acta…',exact=True).wait_for()
        assert page.get_by_role('button',name=re.compile('Reintentar')).is_disabled()
        writing.evaluate('(button) => { button.click(); button.click() }')
        page.clock.fast_forward(16000)
        assert len(attempts)==1 and len(events)==1
        assert writing.is_disabled()
        assert page.get_by_text('Acta · Guardando el acta…',exact=True).is_visible()
        assert not page.get_by_text('Acta · Guardado confirmado',exact=True).count()
        release_write.set()
        page.get_by_text('Acta · Pendiente de confirmación',exact=True).wait_for()
        assert len(attempts)==1 and len(events)==1
        page.clock.fast_forward(8000)
        page.get_by_text('Acta · Guardado confirmado',exact=True).wait_for()
        assert len(attempts)==2 and len(events)==1 and attempts[0]==attempts[1]
        # A separate spectator sees a quiet schedule and resumes via its existing ETag.
        match['status']='scheduled'
        calls.clear()
        spectator=browser.new_page(viewport={'width':390,'height':844})
        spectator.clock.install(time=datetime(2026,12,1))
        spectator.goto(f'http://127.0.0.1:{server.server_port}')
        spectator.wait_for_function("document.querySelector('#connection-status')?.textContent.includes('Última actualización')")
        spectator.clock.fast_forward(31000)
        assert calls==[None],calls
        spectator.evaluate("""() => {
            Object.defineProperty(document,'hidden',{configurable:true,value:true});
            document.dispatchEvent(new Event('visibilitychange'));
        }""")
        spectator.clock.fast_forward(120000)
        assert calls==[None],calls
        spectator.evaluate("""() => {
            Object.defineProperty(document,'hidden',{configurable:true,value:false});
            document.dispatchEvent(new Event('visibilitychange'));
        }""")
        spectator.wait_for_function('feedTimer!==undefined')
        spectator.clock.fast_forward(6000)
        spectator.wait_for_function('!busy && feedTimer!==undefined')
        assert calls==[None,'W/"fixture"'],calls
        browser.close()
    server.shutdown()
print(('WebKit' if webkit else 'Chromium')+' 390 px: guardado visible durante 16 s simulados, doble toque bloqueado, confirmación solo tras respuesta y reenvío del mismo identificador después de 503; calendario conserva la copia y recupera 304; cadencia lenta en calma, cero peticiones oculto y reanudación con ETag.')
