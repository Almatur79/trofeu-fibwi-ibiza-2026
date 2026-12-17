"""Verify the sponsor block and Ibiza guide using Chromium and a loopback fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
INVENTORY = json.loads((ROOT / 'docs/certificacion/calendario-145/inventario.json').read_text())
HTML = (ROOT / 'index.html').read_text().replace(
    '<script>', '<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;', 1)
SNAPSHOT = {
    'categories': [{'id': key} for key in ('u9', 'u10', 'u11', 'u12', 'infantil', 'cadete')],
    'teams': INVENTORY['equipos'], 'venues': [], 'pitches': [], 'groups': [], 'matchCount': 145,
    'matches': [{**match, 'status': 'scheduled', 'home_score': None, 'away_score': None}
                for match in INVENTORY['partidos']],
}
MEDIA = ['MARCA', 'Última Hora', 'AFB', 'Tribuna Sol']
ORGANISERS = ['VELOviajes by Úbico', 'CD Génova']
HEADINGS = {'es': 'Ibiza en invierno', 'ca': 'Eivissa a l’hivern', 'en': 'Ibiza in winter',
            'pt': 'Ibiza no inverno', 'uz': 'Ibiza qishda'}


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/':
            body, media = HTML.encode(), 'text/html'
        elif path == '/api/publico':
            body, media = json.dumps(SNAPSHOT).encode(), 'application/json'
        elif path in ('/planner-core.js', '/planner-ui.js', '/lib/actualizacion-publica.mjs',
                      '/lib/descubre-ibiza.mjs'):
            body, media = (ROOT / path[1:]).read_bytes(), 'text/javascript'
        elif path.startswith('/lib/ibiza/') and (ROOT / 'lib/ibiza' / Path(path).name).is_file():
            body, media = (ROOT / 'lib/ibiza' / Path(path).name).read_bytes(), 'image/webp'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', media)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    with ThreadingHTTPServer(('127.0.0.1', 0), Fixture) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 390, 'height': 850})
        page.goto(f'http://127.0.0.1:{server.server_port}')
        page.locator('.welcome-enter').click()
        page.wait_for_function("document.querySelector('#total-matches')?.textContent==='145'")
        shots = Path('/tmp/trofeu-editorial-capturas')
        shots.mkdir(exist_ok=True)
        for width in (320, 390, 820, 1440):
            page.set_viewport_size({'width': width, 'height': 850})
            page.evaluate("openPage(9)")
            sponsors = page.locator('#content .sponsor-panel')
            assert sponsors.locator('img').count() == 22
            for section, expected in (('media', MEDIA), ('organisers', ORGANISERS)):
                images = sponsors.locator('.sponsor-' + section + ' img')
                assert images.evaluate_all('(imgs)=>imgs.map(i=>i.alt)') == expected
                for item in images.all():
                    item.scroll_into_view_if_needed()
                    item.evaluate('(img)=>img.decode()')
                    assert item.evaluate('(img)=>img.naturalWidth>0 && img.clientWidth>0')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            if width != 320:
                sponsors.screenshot(path=str(shots / f'{width}-patrocinadores.jpg'))
            page.evaluate('openPage(5)')
            guide = page.locator('#content .ibiza-guide')
            guide.wait_for()
            assert guide.locator('.ibiza-card').count() == 6
            assert guide.locator('img').count() == 3
            assert guide.get_by_text('Trofeu fibwi Ibiza de Fútbol Base', exact=False).count() == 1
            assert guide.locator('a[href^="https://"]').count() >= 10
            for item in guide.locator('img').all():
                item.scroll_into_view_if_needed()
                item.evaluate('(img)=>img.decode()')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            if width != 320:
                guide.screenshot(path=str(shots / f'{width}-descubre-ibiza.jpg'))
        for lang, heading in HEADINGS.items():
            page.locator('#language').evaluate(
                '(element, value)=>{element.value=value;element.dispatchEvent(new Event("change"))}', lang)
            page.get_by_role('heading', name=heading, exact=True).wait_for()
            assert page.locator('#content .ibiza-card').count() == 6
        browser.close()
        server.shutdown()
    print('Chromium: 22 logotipos, 6 bloques, 3 imágenes, 5 idiomas y 4 anchos; inventario 145.')


if __name__ == '__main__':
    main()
