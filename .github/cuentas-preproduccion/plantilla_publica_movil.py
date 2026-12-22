"""Check the real public roster with mobile browser engines, without logging names."""
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    with sync_playwright() as playwright:
        for engine in ('chromium','webkit'):
            with getattr(playwright,engine).launch() as browser:
                page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
                page.goto('https://app.trofeuibiza.com/',wait_until='domcontentloaded')
                page.locator('.welcome-enter').tap()
                expect(page.locator('#total-matches')).to_have_text('145')
                page.locator('#nav > button').nth(3).tap()
                page.locator('#cat').select_option(index=4)
                page.locator('.team-search input').fill('UD Collerense')
                page.locator('.team-directory .teamlink').first.tap()
                page.locator('.team-tabs button').nth(2).tap()
                expect(page.locator('.team-roster tbody tr')).to_have_count(15)
                expect(page.locator('section:has(> .team-roster) > ul > li')).to_have_count(3)
                page.locator('#nav > button').nth(3).tap()
                page.locator('#cat').select_option(index=2)
                page.locator('.team-search input').fill('CD Génova')
                page.locator('.team-directory .teamlink').first.tap()
                page.locator('.team-tabs button').nth(2).tap()
                expect(page.locator('.team-roster tbody tr')).to_have_count(7)
                expect(page.locator('section:has(> .team-roster) > ul > li')).to_have_count(2)
                numbers = page.locator('.team-roster tbody td:first-child').all_text_contents()
                mode = Path('.github/cuentas-preproduccion/apertura-inicial.txt').read_text().strip()
                if mode == 'verificar-dorsales':
                    assert numbers == ['1','4','6','8','9','10','11']
                else:
                    assert all(not number for number in numbers)
                if mode == 'verificar-dorsales':
                    for category, team, start, stop in (
                         (1, 'Vitoria SC', 1, 11),
                         (5, 'SD Portmany B', 2, 20),
                    ):
                        page.locator('#nav > button').nth(3).tap()
                        page.locator('#cat').select_option(index=category)
                        page.locator('.team-search input').fill(team)
                        page.locator('.team-directory .teamlink').first.tap()
                        page.locator('.team-tabs button').nth(2).tap()
                        expect(page.locator('.team-roster tbody tr')).to_have_count(stop-start)
                        expect(page.locator('section:has(> .team-roster) > ul > li')).to_have_count(2)
                        assert page.locator('.team-roster tbody td:first-child').all_text_contents() == [
                            str(number) for number in range(start, stop)
                        ]
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
                print(f'::notice::{engine}: ficha pública móvil sin sesión, plantillas existentes y dorsales de CD Génova Sub-11 comprobados.',flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print('::error::Prueba móvil: '+type(error).__name__,flush=True)
        raise SystemExit(1) from None
