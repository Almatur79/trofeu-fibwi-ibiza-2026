"""Two explicitly opted-in, synthetic visitors on the official HTTPS origin."""
import hashlib
from playwright.sync_api import sync_playwright,expect

ORIGIN='https://app.trofeuibiza.com'
CAPTURE='/api/audiencia/visita'

with sync_playwright() as pw:
    for label,engine,width in [('ordenador',pw.chromium,1440),('móvil emulado',pw.webkit,390)]:
        with engine.launch() as browser:
            page=browser.new_page(viewport={'width':width,'height':844},has_touch=width<600,is_mobile=width<600)
            hits=[]
            page.on('response',lambda res: hits.append(res.status) if res.url==ORIGIN+CAPTURE else None)
            entry=page.goto(ORIGIN+'/',wait_until='domcontentloaded')
            print(f'::notice::{label}: portada HTTPS {entry.status}',flush=True)
            page.locator('.welcome-enter').click()
            expect(page.locator('#total-matches')).to_have_text('145',timeout=20000)
            page.locator('#nav > button').nth(4).click()
            consent=page.get_by_text('Estadísticas de audiencia', exact=True)
            expect(consent).to_be_visible(timeout=10000)
            assert not hits
            consent.click()
            with page.expect_response(lambda res:res.url==ORIGIN+CAPTURE,timeout=10000) as action:
                page.get_by_role('button',name='Colaborar con estadísticas opcionales',exact=True).click()
            visitor=page.evaluate("sessionStorage.getItem('trofeu-audience-consent-v1')")
            digest=hashlib.sha256(visitor.encode()).hexdigest() if visitor else 'ausente'
            print(f'::notice::{label}: POST consentimiento HTTP {action.value.status}; huella sintética {digest}',flush=True)
            with page.expect_response(lambda res:res.url==ORIGIN+CAPTURE,timeout=10000) as navigation:
                page.locator('#nav > button').nth(1).click()
            print(f'::notice::{label}: POST Partidos HTTP {navigation.value.status}',flush=True)
            assert len(hits)==2
