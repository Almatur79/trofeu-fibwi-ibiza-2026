"""Chromium exercises the awards components with in-memory fictitious API data."""
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
html = (root / 'index.html').read_text()
styles = html[html.index('<style>'):html.index('</style>')+8]
fixture = '<meta name="viewport" content="width=device-width, initial-scale=1">' + styles + """
<div id="ballot"></div><div id="awards"></div>
<script type="module">
import {mountBallot,mountAwards} from '/lib/premios.mjs';
const a={id:'a',team_id:'home',shirt_number:4,full_name:'Ficticio A'},
 b={id:'b',team_id:'away',shirt_number:7,full_name:'Ficticio B'};
const state={enabled:true,sides:['home','away'],players:[a,b],votes:{}};
const row={player_id:'b',position:1,full_name:b.full_name,shirt_number:7,
 team_id:'away',team_name:'Visitante ficticio',votes:1,played:2};
const data={rankings:{u9:[row]},confirmed:{},matches:[{id:'one',category_id:'u9',
 home:'Local ficticio',away:'Visitante ficticio',kickoff_at:'2026-12-27T13:00:00+01:00',venue:'Campo 1',votes:1}]};
window.sent=[];
const request=async (path,body)=>{
 if(body)window.sent.push(body);
 if(path.includes('voto-rival')){
  Object.assign(state.votes,body?.votes);return state;
 }
 if(body)data.confirmed.u9=row;
 return data;
};
window.addEventListener('DOMContentLoaded',()=>{
 mountBallot(ballot,{language:'es',match:{id:'one',status:'finished'},team:id=>id,request});
 mountAwards(awards,{language:'es',categories:[['u9','Sub-9'],['u10','Sub-10'],['u11','Sub-11'],['u12','Sub-12'],['infantil','Infantil'],['cadete','Cadete']].map(([id,name])=>({id,name})),teamCrest:()=>null,
  openMatch:id=>{window.opened=id},request,canConfirm:true});
});
</script>
"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width in (320,390,820,1440):
        page = browser.new_page(viewport={'width':width,'height':900})
        page.route('http://premios.test/**', lambda route: route.fulfill(
            body=(root/'lib/premios.mjs').read_text() if route.request.url.endswith('.mjs') else fixture,
            content_type='text/javascript' if route.request.url.endswith('.mjs') else 'text/html; charset=utf-8'))
        page.on('dialog', lambda dialog: dialog.accept())
        page.goto('http://premios.test/')
        picks = page.locator('#ballot select')
        expect(picks).to_have_count(2)
        assert picks.evaluate_all('(nodes)=>nodes.map(n=>n.value)') == ['', '']
        assert picks.first.locator('option').all_text_contents()[-1] == '7 · Ficticio B'
        picks.first.select_option('b')
        page.locator('#ballot button').click()
        expect(page.locator('#ballot [role=status]')).not_to_be_empty()
        assert page.evaluate('window.sent[0].votes') == {'home':'b'}
        mobile = page.locator('.award-summary-mobile')
        desktop = page.locator('.award-summary-table')
        if width <= 760:
            expect(mobile).to_be_visible()
            expect(desktop).to_be_hidden()
            expect(mobile.locator('h4')).to_have_count(7)
            expect(mobile.locator('dl').first.locator('dd')).to_have_text(
                ['1', '2', '1', '1', '50%', '0', '1', '0'])
            assert mobile.locator('dt').evaluate_all('(labels)=>labels.every(el=>el.scrollWidth <= el.clientWidth + 1)')
        else:
            expect(desktop).to_be_visible()
            expect(mobile).to_be_hidden()
        page.locator('#awards li button').click()
        assert page.evaluate('window.opened') == 'one'
        page.locator('#awards section select').select_option('b')
        page.locator('#awards section').filter(has=page.locator('select')).locator('button').click()
        assert page.evaluate('window.sent.at(-1)') == {'category':'u9','player':'b'}
        with page.expect_download() as downloading:
            page.locator('#awards button').filter(has_text='CSV').click()
        assert downloading.value.suggested_filename == 'premios-individuales.csv'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.evaluate('window.print=()=>{}')
        page.locator('#awards button').filter(has_text='Imprimir').click()
        expect(page.locator('#awards-print')).to_be_hidden()
        page.emulate_media(media='print')
        expect(page.locator('#awards-print tbody tr')).to_have_count(6)
        expect(page.locator('#ballot')).to_be_hidden()
        pdf=page.pdf(format='A4',margin={'top':'12mm','right':'12mm','bottom':'12mm','left':'12mm'})
        printed=subprocess.check_output(['pdftotext','-','-'],input=pdf).decode()
        assert 'Ganadores' in printed
        assert all(name in printed for name in ('Sub-9','Sub-10','Sub-11','Sub-12','Infantil','Cadete'))
        assert 'Mejor jugador rival' not in printed
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        expect(page.locator('#awards-print')).to_have_count(0)
        print(f' Chromium {width}px: vote, pending match, manual confirmation, CSV and width')
        page.close()
