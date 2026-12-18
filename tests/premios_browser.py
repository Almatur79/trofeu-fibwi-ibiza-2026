"""Chromium exercises the awards components with in-memory fictitious API data."""
from pathlib import Path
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
 mountAwards(awards,{language:'es',categories:[{id:'u9',name:'Sub-9'}],teamCrest:()=>null,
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
        page.locator('#awards li button').click()
        assert page.evaluate('window.opened') == 'one'
        page.locator('#awards section select').select_option('b')
        page.locator('#awards section h4').first.locator('..').locator('button').click()
        assert page.evaluate('window.sent.at(-1)') == {'category':'u9','player':'b'}
        with page.expect_download() as downloading:
            page.locator('#awards button').filter(has_text='CSV').click()
        assert downloading.value.suggested_filename == 'premios-individuales.csv'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(f' Chromium {width}px: vote, pending match, manual confirmation, CSV and width')
        page.close()
