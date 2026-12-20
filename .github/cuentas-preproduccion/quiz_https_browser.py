"""Private HTTPS visual and functional smoke without sporting or analytics writes."""
import os
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from aprovisionar import RENDER, mask, require
from certificar import session


def main():
    invitation = os.environ.get('TROFEU_GATEWAY_TEST_INVITATION', '').strip()
    require(bool(invitation), 'Falta la invitación HTTPS protegida.')
    mask(invitation)
    opener = session(invitation)
    jar = next(handler.cookiejar for handler in opener.handlers if hasattr(handler, 'cookiejar'))
    cookies = []
    for cookie in jar:
        mask(cookie.value)
        cookies.append({'name': cookie.name, 'value': cookie.value, 'url': RENDER,
                        'secure': cookie.secure, 'httpOnly': True})
    require(bool(cookies), 'La pasarela no emitió una cookie de invitación.')
    languages = {'es': 'Reto diario', 'ca': 'Repte diari', 'en': 'Daily challenge',
                 'pt': 'Desafio diário', 'uz': 'Kunlik sinov'}
    host = urlparse(RENDER).hostname
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        context = browser.new_context(viewport={'width': 390, 'height': 844})
        context.add_cookies(cookies)

        def allow_read(route):
            request = route.request
            if request.method not in ('GET', 'HEAD') or urlparse(request.url).hostname != host:
                route.abort()
            else:
                route.continue_()

        context.route('**/*', allow_read)
        page = context.new_page()
        response = page.goto(RENDER, wait_until='domcontentloaded', timeout=45000)
        assert response.status == 200
        welcome = page.locator('#tournament-welcome[open] .welcome-enter')
        if welcome.count():
            welcome.click()
        quiz = page.locator('.quiz-challenge')
        for language, caption in languages.items():
            page.select_option('#language', language)
            expect(quiz.locator('summary')).to_contain_text(caption)
            quiz.locator('summary').click()
            expect(quiz.locator('fieldset')).to_have_count(5)
            for width, height in ((320,700),(390,844),(820,1180),(844,390),(1440,900)):
                page.set_viewport_size({'width': width, 'height': height})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2'), (language, width)
        for group in quiz.locator('fieldset').all():
            assert group.locator('.quiz-letter').all_text_contents() == list('ABCD')
            group.locator('.quiz-option').first.click()
        expect(quiz.get_by_role('progressbar')).to_have_attribute('aria-valuenow','5')
        quiz.locator('button[type=submit]').click()
        expect(quiz.locator('.quiz-score')).to_have_text(r_score())
        print('Render HTTPS privado: cinco idiomas por cinco tamaños; Quiz completado sin escrituras de red.')


def r_score():
    import re
    return re.compile(r'^[0-5] / 5$')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(f'Quiz HTTPS: {type(error).__name__}') from None
