"""Verify the installation assets served to fresh mobile browser profiles."""
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

base = 'https://app.trofeuibiza.com/'
assets = Path('lib/trofeu-icon')
manifest_name = 'manifest-b-v1.webmanifest'

with sync_playwright() as pw:
    for engine, device in ((pw.webkit, 'iPhone 13'), (pw.chromium, 'Pixel 7')):
        with engine.launch() as browser:
            context = browser.new_context(**pw.devices[device])
            page = context.new_page()
            response = page.goto(base, wait_until='domcontentloaded')
            assert response.status == 200 and not response.request.redirected_from
            paths = {rel: page.locator(f'link[rel="{rel}"]').get_attribute('href')
                     for rel in ('manifest', 'apple-touch-icon', 'icon')}
            manifest_url = urljoin(base, paths['manifest'])
            assert manifest_url.endswith('/'+manifest_name)
            manifest_response = context.request.get(manifest_url)
            assert manifest_response.ok
            assert manifest_response.headers['content-type'].startswith('application/manifest+json')
            assert manifest_response.body() == (assets/manifest_name).read_bytes()
            manifest = manifest_response.json()
            assert (manifest['id'], manifest['start_url'], manifest['scope']) == ('/', '/', '/')
            assert manifest['display'] == 'standalone'
            assert {item['sizes'] for item in manifest['icons']} == {'192x192', '512x512'}
            pngs = [(urljoin(base, paths['apple-touch-icon']), 180)]
            pngs.extend((urljoin(manifest_url, item['src']), int(item['sizes'].split('x')[0]))
                        for item in manifest['icons'])
            for url, size in pngs:
                asset = context.request.get(url)
                assert asset.ok and asset.headers['content-type'].startswith('image/png')
                assert asset.body() == (assets/f'app-b-v1-{size}.png').read_bytes()
                dimensions = page.evaluate("""async url => {
                    const image = new Image();
                    image.src = url;
                    await image.decode();
                    return [image.naturalWidth, image.naturalHeight];
                }""", url)
                assert dimensions == [size, size]
            favicon = context.request.get(urljoin(base, paths['icon']))
            assert favicon.ok and favicon.headers['content-type'].startswith('image/x-icon')
            assert favicon.body() == (assets/'favicon-b-v1.ico').read_bytes()
            print(f'::notice::{device} emulado: portada sin invitación, manifiesto y favicon correctos, PNG oficiales 180/192/512 descargados y decodificados.')
