"""Verify live HTTPS data with a stale snapshot injected only into the browser."""
import json

from playwright.sync_api import expect, sync_playwright

from acceso_individual_https import BASE, credential

with sync_playwright() as playwright, playwright.chromium.launch() as browser:
    fresh = browser.new_page()
    response = fresh.request.get(BASE + '/api/publico')
    assert response.ok
    state = response.json()
    match = next(row for row in state['matches'] if row['id'] == 'oficial-084')
    assert (match['status'], match['home_score'], match['away_score']) == ('finished', 3, 1)
    fresh.close()

    page = browser.new_page(viewport={'width': 390, 'height': 844})
    stale = json.loads(json.dumps(state))
    next(row for row in stale['matches'] if row['id'] == 'oficial-084').update(
        status='live', home_score=1, away_score=1)
    for row in stale['matches']:
        if row['category_id'] == 'u10' and row['phase'] == 'semifinal':
            row.update(home_team_id=None, away_team_id=None)
    requests = []

    def feed(route):
        requests.append(route.request.header_value('if-none-match'))
        if len(requests) == 1:
            route.fulfill(json=stale, headers={'ETag': '"fixture-stale"'})
        else:
            route.continue_()

    page.route('**/api/publico', feed)
    page.goto(BASE, wait_until='domcontentloaded')
    page.locator('.welcome-enter').click()
    page.locator('#nav > button').last.click()
    page.locator('.more-screen').get_by_role('button', name='Acceso organización').click()
    page.get_by_label('Código personal').fill(credential('TROFEU_GATEWAY_TEST_CODE'))
    page.get_by_role('button', name='Iniciar sesión').click()
    expect(page.get_by_role('heading', name='Responsable de campo', exact=True)).to_be_visible(timeout=20000)
    page.locator('#cat').select_option(index=1)
    page.evaluate('openPage(10)')
    expect(page.locator('.knockout-semifinals')).to_be_visible()
    expect(page.locator('.knockout-semifinals .teamlink')).to_have_count(4, timeout=45000)
    assert '"fixture-stale"' in requests[1:]
    print('::notice::La pestaña abierta con sesión de campo revalidó la copia 1–1 y mostró los cuatro semifinalistas sin recargar.')
