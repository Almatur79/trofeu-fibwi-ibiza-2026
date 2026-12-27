"""Browser regression for rejected and stalled authentication on the real page."""
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
html = (root/'index.html').read_text().replace('<script>',
    '<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;window.TROFEU_PERSONAL_LOGIN=true;</script><script>',1)
inventory = json.loads((root/'docs/certificacion/calendario-145/inventario.json').read_text())
snapshot = {'categories':[{'id':k} for k in ('u9','u10','u11','u12','infantil','cadete')],
            'teams':inventory['equipos'],'matches':inventory['partidos'],'matchCount':145,
            'venues':[],'pitches':[],'groups':[]}


def check(browser, device):
    with browser.new_context(**device) as context:
        page=context.new_page()
        page.clock.install()
        page.add_init_script("Object.defineProperty(AbortSignal, 'timeout', {value:undefined, configurable:true})")
        mode='reject'
        pending=[]
        def intercept(route):
            url=urlparse(route.request.url)
            path=url.path
            if url.hostname!='fixture.test':
                return route.abort()
            if path=='/':
                return route.fulfill(body=html,content_type='text/html')
            if path=='/api/publico':
                return route.fulfill(json=snapshot)
            if path=='/sandbox/auth/v1/token':
                if mode=='reject':
                    return route.fulfill(status=401,json={'message':'Rechazado'})
                if mode=='token':
                    pending.append(route)
                    return
                return route.fulfill(json={'access_token':'fixture','user':{'id':'field'}})
            if path=='/sandbox/rest/v1/user_roles':
                if mode=='profile':
                    pending.append(route)
                    return
                return route.fulfill(json=[{'role':'field_operator','user_id':'field'}])
            if path=='/sandbox/rest/v1/field_assignments':
                if mode=='assignments':
                    pending.append(route)
                    return
                return route.fulfill(json=[{'pitch_id':'kiko1'}])
            if path=='/sandbox/rest/v1/matches' and mode=='matches':
                pending.append(route)
                return
            if path=='/sandbox/rest/v1/matches':
                return route.fulfill(json=[])
            file=root/path.lstrip('/')
            if file.is_file():
                return route.fulfill(path=file,content_type='text/javascript' if path.endswith(('.mjs','.js')) else None)
            return route.fulfill(status=404)
        page.route('**/*',intercept)
        page.goto('https://fixture.test/')
        page.evaluate('window.testFallback = networkDeadline(1000)')
        assert page.evaluate('window.testFallback.aborted') is False
        page.clock.fast_forward(1100)
        assert page.evaluate('window.testFallback.aborted') is True
        welcome=page.locator('.welcome-enter')
        if welcome.is_visible():
            welcome.click()
        page.locator('#nav > button').last.click()
        page.locator('.more-screen').get_by_role('button',name='Acceso organización').click()
        for phase in ('reject','token','profile'):
            mode=phase
            page.get_by_label('Código personal').fill('fixture')
            page.get_by_role('button',name='Iniciar sesión').click()
            if phase!='reject':
                expect(page.get_by_role('button',name='Comprobando acceso…')).to_be_disabled()
                for _ in range(50):
                    if pending:
                        break
                    page.wait_for_timeout(20)
                assert pending
                page.clock.fast_forward(19000)
                expect(page.get_by_text('El servidor no ha respondido a tiempo.',exact=False)).to_be_visible()
                pending.pop().abort()
            else:
                expect(page.get_by_text('Credenciales o sesión rechazadas.',exact=False)).to_be_visible()
            expect(page.get_by_role('button',name='Iniciar sesión')).to_be_enabled()
        mode='assignments'
        page.get_by_label('Código personal').fill('fixture')
        page.get_by_role('button',name='Iniciar sesión').click()
        retry=page.get_by_role('button',name='Actualizar mis partidos')
        expect(retry).to_be_visible()
        for phase in ('assignments','matches'):
            if phase=='matches':
                mode=phase
                retry.click()
            for _ in range(50):
                if pending:
                    break
                page.wait_for_timeout(20)
            assert pending
            page.clock.fast_forward(19000)
            expect(page.locator('.operator-panel').get_by_text('El servidor no ha respondido a tiempo.',exact=False)).to_be_visible()
            expect(retry).to_be_enabled()
            pending.pop().abort()
        mode='recovered'
        retry.click()
        expect(page.get_by_text('No tienes partidos asignados.',exact=True)).to_be_visible()
    print('401 y bloqueos de token, perfil, asignaciones y partidos: controles disponibles y reintento verificado.',flush=True)


with sync_playwright() as pw:
    executable=os.getenv('TROFEU_CHROMIUM')
    with pw.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox']) as chrome:
        check(chrome,pw.devices['Pixel 7'])
    if os.getenv('TROFEU_WEBKIT')=='1':
        with pw.webkit.launch() as safari:
            check(safari,pw.devices['iPhone 13'])
