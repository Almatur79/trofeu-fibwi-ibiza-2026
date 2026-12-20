"""Public user journeys on the actual frontend with an isolated calendar fixture."""
from base64 import b64decode
from copy import deepcopy
from datetime import datetime
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'index.html').read_text().replace(
    '<script>','<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;</script><script>',1)
inventory=json.loads((ROOT/'docs/certificacion/calendario-145/inventario.json').read_text())
categories=['u9','u10','u11','u12','infantil','cadete']
snapshot={
    'matchCount':145, 'categories':[{'id':i} for i in categories], 'teams':inventory['equipos'],
    'matches':[{**m,'status':'scheduled','home_score':None,'away_score':None} for m in inventory['partidos']],
    'groups':[], 'venues':[], 'pitches':[],
}
crest_target,crest_source=snapshot['teams'][:2]
crest_source.update(crest_revision='source-inicial',crest_url=f"/api/escudos?id={crest_source['id']}&v=source-inicial")
fixture_crest=b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRaoAAAAASUVORK5CYII=')

for match in snapshot['matches']:
    match['pitch_id']={'kiko1':'kiko-1','kiko2':'kiko-2','putxet1':'putxet-1','putxet2':'putxet-2',
                       'rafel1':'rafel-1','rafel2':'rafel-2','antoni':'antoni-0'}.get(match['pitch_id'],match['pitch_id'])
for venue in sorted({m['venue'] for m in snapshot['matches']}):
    snapshot['venues'].append({'id':venue,'name':venue,'maps_url':'https://maps.google.com/?q=Ibiza'})
for match in {m['pitch_id']:m for m in snapshot['matches']}.values():
    snapshot['pitches'].append({'id':match['pitch_id'],'name':match['venue'],'venue_id':match['venue']})


def run(browser,engine):
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=engine=='Chromium')
    feed=deepcopy(snapshot)
    exceptions=[]
    crest_edits=[]
    failed_crest=False
    screenshots=os.environ.get('TROFEU_CAPTURAS')
    def capture(name):
        if screenshots:
            page.screenshot(path=str(Path(screenshots)/f'trofeu-{engine.lower()}-{name}.png'))
    page.on('pageerror',lambda error:exceptions.append(str(error)))
    def route(handler):
        nonlocal failed_crest
        url=urlparse(handler.request.url)
        path=url.path
        if url.hostname!='fixture.test':
            return handler.abort()
        if path=='/':
            return handler.fulfill(body=html,content_type='text/html')
        if path=='/api/publico':
            return handler.fulfill(json=feed)
        if path=='/api/escudos':
            if handler.request.method=='POST':
                assert handler.request.header_value('authorization')=='Bearer fixture-superadmin'
                crest_edits.append(handler.request.post_data_json)
                return handler.fulfill(json={'revision':f'guardado-{len(crest_edits)}'})
            if url.query.endswith('v=source-inicial') and not failed_crest:
                failed_crest=True
                return handler.fulfill(status=503)
            return handler.fulfill(body=fixture_crest,content_type='image/png')
        if path=='/api/plantilla-publicada':
            return handler.fulfill(json={'players':[],'coaches':[]})
        if path=='/api/equipaciones':
            return handler.fulfill(json={'home_kit_url':None})
        if path=='/api/contenidos':
            return handler.fulfill(json=[])
        if path=='/api/audiencia/visita':
            return handler.fulfill(status=204)
        file=ROOT/path.lstrip('/')
        if file.is_file():
            mime='text/javascript' if file.suffix in ('.mjs','.js') else None
            return handler.fulfill(path=file,content_type=mime)
        return handler.fulfill(status=401)
    page.route('**/*',route)
    page.clock.install(time=datetime.fromisoformat('2026-12-20T13:00:00+00:00'))
    page.goto('http://fixture.test/')
    page.locator('.welcome-enter').tap()
    expect(page.locator('#total-matches')).to_have_text('145')
    nav=page.locator('#nav > button')
    nav.nth(1).tap()
    expect(page.locator('.match-card')).to_have_count(145)
    source_badge = page.locator('.match-card img.team-crest').first
    source_badge.scroll_into_view_if_needed()
    page.clock.run_for(1900)
    expect(source_badge).to_have_attribute('src',crest_source['crest_url']+'&reintento=1')
    page.evaluate('window.scrollTo(0,0)')
    capture('calendario-movil')
    first_match=snapshot['matches'][0]
    page.locator('.match-selects select').nth(1).select_option(first_match['home_team_id'])
    cards=page.locator('.match-card')
    assert 1<=cards.count()<145
    assert cards.first.locator('a').get_attribute('href').startswith('https://')
    cards.first.locator('.teamlink').first.tap()
    expect(page.locator('.team-profile-heading')).to_be_visible()
    page.locator('.team-profile-heading button').tap()
    expect(page.locator('.team-profile-heading button')).to_have_attribute('aria-pressed','true')
    page.locator('.team-tabs button').nth(1).tap()
    expect(page.locator('.match-card').first).to_be_visible()
    page.locator('.team-tabs button').nth(2).tap()
    expect(page.locator('.team-profile-heading + .team-metrics')).to_be_visible()
    expect(page.locator('[aria-live=polite]').filter(has_text='plantilla')).to_be_visible()
    page.reload()
    nav.nth(4).tap()
    page.locator('.more-option').nth(3).tap()
    expect(page.locator('.match-card').first).to_be_visible()
    favourite_id=page.evaluate("JSON.parse(localStorage.getItem('trofeu-favorites'))[0]")
    favourite_card=page.locator('.match-card').first
    revised=next(m for m in feed['matches'] if m['id']==favourite_card.get_attribute('data-match-id'))
    assert revised['phase']=='group'
    favour=next(t for t in feed['teams'] if t['id']==favourite_id)
    favour_name=favour['name']
    assert favourite_id in (revised['home_team_id'],revised['away_team_id'])
    was_home=favour['id']==revised['home_team_id']
    revised.update(status='finished',home_score=3 if was_home else 1,away_score=1 if was_home else 3)
    with page.expect_response(lambda response: response.url.endswith('/api/publico') and response.status==200):
        page.clock.fast_forward(71000)
    expect(favourite_card.locator('.match > b')).to_have_text('3 – 1' if was_home else '1 – 3')
    nav.nth(2).tap()
    page.locator('#cat').select_option(index=categories.index(favour['category_id']))
    groups=page.locator('.standings-group').filter(has=page.get_by_role('rowheader',name=favour_name,exact=True))
    entry=groups.locator('table').first.get_by_role('row').filter(
        has=page.get_by_role('rowheader',name=favour_name,exact=True))
    expect(entry.locator('td').last).to_have_text('3')
    groups.get_by_text('Ver estadísticas completas',exact=True).tap()
    stats=groups.locator('table').nth(1).get_by_role('row').filter(
        has=page.get_by_role('rowheader',name=favour_name,exact=True))
    expect(stats.locator('td')).to_have_text(['3','1','0'])
    entry.get_by_role('button',name=favour_name,exact=True).tap()
    expect(page.locator('.team-metrics strong').nth(3)).to_have_text('3')
    print(f'{engine}: nuevo resultado refleja el tanteo en Favoritos, los puntos en Clasificación y la ficha, y GF/GC en estadísticas.',flush=True)
    for lang in ('es','ca','en','pt','uz'):
        page.locator('#language').select_option(lang)
        expect(page.locator('html')).to_have_attribute('lang',lang)
        for width,height in ((320,700),(390,844),(844,390),(820,1180),(1440,900)):
            page.set_viewport_size({'width':width,'height':height})
            nav.nth(2).tap()
            expect(page.locator('#content table').first).to_be_visible()
            geometry=page.evaluate('''() => ({viewport:innerWidth, document:document.documentElement.scrollWidth,
                overflow:[...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right>innerWidth+2)
                    .slice(0,8).map(e => [e.tagName,e.id,e.getAttribute('class'),Math.round(e.getBoundingClientRect().right)])})''')
            assert geometry['document']<=geometry['viewport']+2,(lang,width,'standings',geometry)
            if lang=='uz' and width==320:
                capture('clasificacion-uz-320')
            nav.nth(3).tap()
            expect(page.locator('.team-card').first).to_be_visible()
            nav.nth(4).tap()
            page.locator('.more-option').first.tap()
            expect(page.locator('.knockout')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2'),(lang,width,'bracket')
    page.locator('#language').select_option('es')
    nav.nth(4).tap()
    page.locator('.more-option').nth(2).tap()
    expect(page.locator('.venue-directory')).to_be_visible()
    capture('instalaciones-escritorio')
    expect(page.locator('.venue-map-all')).to_have_attribute('href', 'https://maps.app.goo.gl/Mm9PNnyB1eFxcMzM6')
    nav.nth(4).tap()
    page.locator('.more-option').nth(5).tap()
    expect(page.get_by_text('Ibiza en invierno',exact=False).first).to_be_visible()
    nav.nth(0).tap()
    quiz=page.locator('.quiz-challenge')
    quiz.locator('summary').tap()
    expect(quiz.locator('fieldset')).to_have_count(5)
    # The public feed deliberately keeps returning an old version after each save.
    page.evaluate("""() => {
        session={access_token:'fixture-superadmin'};
        const panel=document.createElement('section');
        panel.id='crest-fixture';
        document.querySelector('main').append(panel);
        attachCrestAdmin(panel);
    }""")
    page.on('dialog',lambda dialog:dialog.accept())
    crest=page.locator('#crest-fixture')
    crest.locator('summary').tap()
    crest.get_by_label('Equipo',exact=True).select_option(crest_target['id'])
    assert crest.locator('.crest-placeholder').count()==1
    for attempt in (1,2):
        crest.get_by_label('Reutilizar escudo de').select_option(crest_source['id'])
        crest.get_by_role('button',name='Guardar escudo').tap()
        expect(crest.locator('img')).to_have_attribute('src',
            f"/api/escudos?id={crest_target['id']}&v=guardado-{attempt}")
        expected_revision=None if attempt==1 else 'guardado-1'
        assert crest_edits[-1]['revision']==expected_revision
    print(f'{engine}: edición consecutiva del escudo con la copia pública todavía antigua.',flush=True)
    assert not exceptions,exceptions
    print(f'{engine}: 145 tarjetas, filtro de equipo, campo/mapa, ficha, favoritos persistidos, plantilla vacía, clasificaciones, cruces, turismo y Quiz; 5 idiomas × 5 tamaños.',flush=True)
    page.close()


with sync_playwright() as pw:
    if os.environ.get('TROFEU_BROWSER')!='webkit':
        with pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) as chromium:
            run(chromium,'Chromium')
    if os.environ.get('TROFEU_BROWSER')=='webkit' or Path(pw.webkit.executable_path).exists():
        with pw.webkit.launch() as webkit:
            run(webkit,'WebKit')
