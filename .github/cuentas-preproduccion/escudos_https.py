"""Read-only visual verification of the private, hosted crest inventory."""
from collections import Counter
import json
import os
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError

from playwright.sync_api import expect, sync_playwright

from aprovisionar import RENDER, mask, require
from certificar import session

stage = "invitación"


def main():
    global stage
    invitation = os.environ.get('TROFEU_GATEWAY_TEST_INVITATION', '').strip()
    require(bool(invitation), 'Falta la invitación HTTPS protegida.')
    mask(invitation)
    opener = session(invitation)
    stage = "inventario HTTPS"
    for attempt in range(4):
        try:
            with opener.open(RENDER + '/api/publico', timeout=30) as reply:
                snapshot = json.load(reply)
            break
        except HTTPError as error:
            status = error.code
            error.close()
            print(f'Inventario HTTPS: HTTP {status}, intento {attempt + 1}.', flush=True)
            if status not in (429, 503) or attempt == 3:
                raise
            sleep(5)
    teams = snapshot['teams']
    expected = {team['crest_url'] for team in teams}
    assert len(teams) == len(expected) == 53
    assert all(url.startswith('/api/escudos?id=') for url in expected)
    jar = next(handler.cookiejar for handler in opener.handlers if hasattr(handler, 'cookiejar'))
    cookies = []
    for cookie in jar:
        mask(cookie.value)
        cookies.append({'name': cookie.name, 'value': cookie.value, 'url': RENDER,
                        'secure': cookie.secure, 'httpOnly': True})
    captures = Path(os.environ['RUNNER_TEMP']) / 'escudos-webkit'
    captures.mkdir(exist_ok=True)
    with sync_playwright() as pw, pw.webkit.launch() as browser:
        context = browser.new_context(**pw.devices['iPhone 13'])
        context.add_cookies(cookies)
        # Playwright routing disables HTTP caching, unlike Safari. Guard the
        # application fetch calls without intercepting image requests.
        context.add_init_script("""() => {
            const request=window.fetch.bind(window);
            window.fetch=(input, options) => {
                const method=options?.method || input?.method || 'GET';
                if (!['GET','HEAD'].includes(method.toUpperCase()))
                    return Promise.reject(new Error('Visual check: read only'));
                return request(input,options);
            };
            navigator.sendBeacon=()=>false;
        }""")
        page = context.new_page()
        asset_status = Counter()
        page.on('response', lambda response: asset_status.update([response.status])
                if '/api/escudos?' in response.url else None)
        stage = "carga HTTPS de la portada"
        landing = page.goto(RENDER, wait_until='domcontentloaded', timeout=45000)
        assert landing.status == 200
        candidate_served = b'&reintento=1' in landing.body()
        welcome = page.locator('#tournament-welcome[open] .welcome-enter')
        if welcome.count():
            stage = 'entrada al torneo'
            welcome.tap()
        stage = 'inventario visible'
        expect(page.locator('#total-matches')).to_have_text('145', timeout=45000)
        nav = page.locator('#nav > button')
        category = page.locator('#cat')

        def crests(selector):
            badges = page.locator(selector + ":visible")
            if not badges.count():
                print(f'::error::{stage}: ningún elemento img.team-crest en la vista.')
                raise AssertionError('No hay elementos de imagen')
            entries = badges.evaluate_all("""images => images.map(image => {
                const r=image.getBoundingClientRect(), style=getComputedStyle(image);
                return {src:image.getAttribute('src')?.replace(/&reintento=1$/,''), width:r.width, height:r.height,
                       visible:style.visibility==='visible'};
            })""")
            values = {entry['src'] for entry in entries}
            unexpected = len(values - expected)
            hidden = sum(not (x['width']>0 and x['height']>0 and x['visible']) for x in entries)
            if unexpected or hidden:
                print(f'::error::{stage}: {len(entries)} imágenes, {len(values)} escudos, '
                      f'{unexpected} URL fuera del inventario y {hidden} cajas sin geometría visible.')
                raise AssertionError('Inventario o geometría de los escudos')


            # Progress through the lazy images as a reader scrolls. A request
            # storm from making every duplicate eager is not a mobile journey.
            for start in range(0, len(entries), 6):
                chunk = badges.evaluate_all("""(images,start) => {
                    const set=images.slice(start,start+6);
                    set.at(-1)?.scrollIntoView({block:'center'});
                    return set.map(image => image.getAttribute('src')?.replace(/&reintento=1$/,''));
                }""", start)
                deadline = monotonic() + 8
                while True:
                    stats = badges.evaluate_all("""(images, paths) => paths.map(path => {
                        const matches=images.filter(img=>img.getAttribute('src')?.replace(/&reintento=1$/,'')===path);
                        return {loaded:matches.some(img=>img.complete&&img.naturalWidth>0),path};
                    })""", chunk)
                    if all(item['loaded'] for item in stats):
                        break
                    if monotonic() >= deadline:
                        missing = sum(not item['loaded'] for item in stats)
                        print(f'::error::{stage}: {missing} de {len(chunk)} imágenes del tramo sin decodificar. HTTP de escudos: {dict(asset_status)}.')
                        raise AssertionError('No se decodificó un escudo visible')
                    sleep(.10)
            page.evaluate("window.scrollTo(0, 0)")
            return values

        stage = 'abrir Partidos'
        nav.nth(1).tap()
        expect(page.locator('.match-card')).to_have_count(145)
        page.screenshot(path=str(captures / '00-diagnostico-partidos.png'))
        stage = 'decodificar escudos de Partidos'
        faults = []
        try:
            match_crests = crests('.match-card img.team-crest')
            if match_crests != expected:
                print(f'::error::Partidos: {len(match_crests)} de {len(expected)} escudos identificados.')
                faults.append('inventario de Partidos')
            placeholders = page.locator('.match-card .teamlink .crest-placeholder:visible').count()
            if placeholders:
                print(f'::error::Partidos presenta {placeholders} iniciales de equipo. HTTP de escudos: {dict(asset_status)}.')
                faults.append('iniciales en Partidos')
        except AssertionError:
            faults.append('decodificación en Partidos')
        stage = 'captura de Partidos'
        page.screenshot(path=str(captures / '01-partidos-iphone.png'))

        totals = {'clasificación': set(), 'equipos': set(), 'grupos': set(), 'fichas': set()}
        for index, cat_id in enumerate(('u9', 'u10', 'u11', 'u12', 'infantil', 'cadete')):
            stage = f"selector de categoría {cat_id}"
            nav.nth(3).tap()
            category.select_option(index=index)
            wanted = {t['crest_url'] for t in teams if t['category_id']==cat_id}
            stage = f"clasificación {cat_id}"
            nav.nth(2).tap()
            assert crests('#content table img.team-crest') == wanted
            totals['clasificación'].update(wanted)
            if cat_id == 'u11':
                page.screenshot(path=str(captures / '02-clasificacion-iphone.png'))
            stage = f"grupos {cat_id}"
            nav.nth(4).tap()
            page.locator('.more-option').nth(1).tap()
            assert crests('#content img.team-crest') == wanted
            totals['grupos'].update(wanted)
            stage = f"equipos y fichas {cat_id}"
            nav.nth(3).tap()
            assert crests('.team-card img.team-crest') == wanted
            totals['equipos'].update(wanted)
            if cat_id == 'u11':
                page.screenshot(path=str(captures / '03-equipos-iphone.png'))
            for team in (t for t in teams if t['category_id']==cat_id):
                nav.nth(3).tap()
                page.locator('.team-card .teamlink').filter(has_text=team['name']).filter(
                    has=page.locator(f'img[src^="{team["crest_url"]}"]')).tap()
                assert crests('.team-profile-heading img.team-crest') == {team['crest_url']}
                totals['fichas'].add(team['crest_url'])
                page.locator('.team-profile-heading .team-favourite').tap()
            if cat_id == 'u11':
                page.screenshot(path=str(captures / '04-ficha-iphone.png'))
        assert all(found == expected for found in totals.values())
        stage = "favoritos"
        nav.nth(4).tap()
        page.locator('.more-option').nth(3).tap()
        assert crests('#content h2 img.team-crest') == expected
        page.screenshot(path=str(captures / '05-favoritos-iphone.png'))
        print('::notice::WebKit iPhone 13 por HTTPS: 53 escudos renderizados en clasificación, grupos, equipos, fichas y favoritos.')
        if faults:
            stage = 'Partidos tras recorrer el resto de secciones'
            nav.nth(1).tap()
            expect(page.locator('.match-card')).to_have_count(145)
            if crests('.match-card img.team-crest') == expected:
                page.screenshot(path=str(captures / '06-partidos-tras-navegar-iphone.png'))
                print('::notice::Los 53 escudos se decodificaron en Partidos tras navegar por las demás vistas.')
        if not candidate_served:
            print('::error::La portada aún corresponde al despliegue anterior.')
        assert candidate_served and not faults
        print('::notice::Los 53 escudos también se verificaron en las tarjetas de Partidos de la candidata.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        kind = str(error).splitlines()[0] if str(error) else type(error).__name__
        # Do not publish URLs or response contents from browser exceptions.
        action=kind.split(':',1)[0].split(' ')[0]
        if not action.startswith(('Page.', 'Locator.', 'Browser', 'Timeout')):
            action=type(error).__name__
        print(f'::error::Escudos HTTPS, {stage}: {action}.')
        raise SystemExit(1) from None
