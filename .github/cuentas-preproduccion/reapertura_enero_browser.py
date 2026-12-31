"""Check the official site in a new browser context with no credentials."""
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as playwright, playwright.chromium.launch() as browser:
    context = browser.new_context(locale='es-ES')
    assert not context.cookies()
    page = context.new_page()
    response = page.goto('https://app.trofeuibiza.com/', wait_until='domcontentloaded')
    assert response.status == 200 and not response.request.redirected_from
    page.locator('.welcome-enter').click()
    expect(page.locator('#total-matches')).to_have_text('145')
    nav = page.locator('#nav > button')
    nav.nth(1).click()
    expect(page.locator('.match-card').first).to_be_visible()
    nav.nth(2).click()
    expect(page.locator('#content table').first).to_be_visible()
    nav.last.click()
    page.get_by_role('button', name='Eliminatorias', exact=False).click()
    expect(page.locator('.knockout-semifinals')).to_be_visible()
    assert not any('trofeu-ensayo' in cookie['name'] for cookie in context.cookies())
    print('::notice::Chromium de incógnito: resultados, clasificaciones y eliminatorias sin invitación ni credenciales.')
