"""Mi Trofeu and Quiz on the real page, with only local browser fixtures."""
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import Error, sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'index.html').read_text().replace('<script>','<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;</script><script>',1)
inventory=json.loads((ROOT/'docs/certificacion/calendario-145/inventario.json').read_text())
categories=[{'id':k,'name':k} for k in ('u9','u10','u11','u12','infantil','cadete')]
catalogue={'categories':categories,'teams':inventory['equipos'],'matches':inventory['partidos'],
           'matchCount':145,'venues':[],'pitches':[],'groups':[]}
def run(browser,engine):
    page=browser.new_page(viewport={'width':320,'height':800})
    errors=[]
    requests=[]
    rate_limit_next=False
    initial_failure=True
    feed_requests=0
    page.on('pageerror',lambda error: errors.append(str(error)))
    def route(handler):
        nonlocal rate_limit_next,feed_requests,initial_failure
        url=urlparse(handler.request.url)
        path=url.path
        if url.hostname!='trofeu.test':return handler.abort()
        requests.append((handler.request.method,path))
        if path=='/':return handler.fulfill(body=html,content_type='text/html')
        if path=='/api/publico':
            feed_requests+=1
            if initial_failure:
                initial_failure=False
                return handler.fulfill(status=503)
            if rate_limit_next:
                rate_limit_next=False
                return handler.fulfill(status=429,headers={'Retry-After':'45'})
            return handler.fulfill(json=catalogue)
        if path=='/api/contenidos':return handler.fulfill(json=[])
        if path=='/api/audiencia/visita':return handler.fulfill(status=204)
        file=ROOT/path.lstrip('/')
        if file.is_file():
            mime='text/javascript' if path.endswith(('.mjs','.js')) else None
            return handler.fulfill(path=file,content_type=mime)
        return handler.fulfill(status=404)
    page.route('**/*',route)
    page.clock.install(time=datetime.fromisoformat('2026-12-19T13:00:00+00:00'))
    page.add_init_script("localStorage.setItem('trofeu-welcome-2026-day','2026-12-19')")
    page.goto('http://trofeu.test/')
    enter=page.locator('#tournament-welcome[open] .welcome-enter')
    if enter.count():enter.click()
    quiz=page.locator('.quiz-challenge')
    expect(quiz.locator('summary')).to_be_visible()
    assert not any(path.endswith('.json') for _,path in requests)
    status=page.locator('#connection-status')
    expect(status).to_contain_text('aún no disponibles')
    expect(status).not_to_contain_text('última copia')
    with page.expect_response(lambda response: response.url.endswith('/api/publico') and response.status==200):
        page.clock.fast_forward(31000)
    expect(status).to_contain_text('Última actualización')
    saved_count=page.locator('#total-matches').text_content()
    rate_limit_next=True
    with page.expect_response(lambda response: response.url.endswith('/api/publico') and response.status==429):
        page.clock.fast_forward(31000)
    expect(status).to_contain_text('Sin conexión')
    expect(page.locator('#total-matches')).to_have_text(saved_count)
    limited_count=feed_requests
    page.clock.fast_forward(43000)
    assert feed_requests==limited_count
    with page.expect_response(lambda response: response.url.endswith('/api/publico') and response.status==200):
        page.clock.fast_forward(3000)
    expect(status).not_to_contain_text('Sin conexión')
    expect(page.locator('#total-matches')).to_have_text(saved_count)

    page.context.set_offline(True)
    expect(status).to_contain_text('Se conserva la última copia')
    page.locator('#nav > button').nth(1).click()
    expect(page.locator('.match-card').first).to_be_visible()
    assert page.locator('.match-card').count()>0
    with page.expect_response(lambda response: response.url.endswith('/api/publico') and response.status==200):
        page.context.set_offline(False)
    expect(status).not_to_contain_text('Sin conexión')
    page.locator('#nav > button').first.click()
    label = page.locator('#nav .nav-standings')
    expect(label).to_have_text('Clasificación')
    layout=label.evaluate('''el=>{
        const text=[...el.childNodes].find(node=>node.nodeType===Node.TEXT_NODE);
        const range=document.createRange();
        range.selectNode(text);
        const ink=range.getBoundingClientRect(), box=el.getBoundingClientRect(), style=getComputedStyle(el);
        return {ink:[ink.left,ink.right],box:[box.left,box.right],whiteSpace:style.whiteSpace,
                width:innerWidth, scroll:el.scrollWidth, client:el.clientWidth, font:style.fontSize,
                lines:range.getClientRects().length};
    }''')
    assert layout['whiteSpace']=='nowrap' and layout['lines']==1 and (
        layout['box'][0] <= layout['ink'][0] <= layout['ink'][1] <= layout['box'][1]
    ), layout

    summaries={'es':'Reto diario','ca':'Repte diari','en':'Daily challenge','pt':'Desafio diário','uz':'Kunlik sinov'}
    for language,title in summaries.items():
        page.select_option('#language',language)
        expect(quiz.locator('summary')).to_contain_text(title)
        quiz.locator('summary').click()
        expect(quiz.locator('fieldset')).to_have_count(5)
        for width,height in ((320,700),(390,844),(820,1180),(844,390),(1440,900)):
            page.set_viewport_size({'width':width,'height':height})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2'), (engine,language,width)
    progress=quiz.get_by_role('progressbar')
    expect(progress).to_have_attribute('aria-valuenow','0')
    bank=json.loads((ROOT/'lib/quiz/Trofeu_Quiz_Challenge_2026.json').read_text())
    answers={question['id']:question['correctIndex'] for question in bank['questions']}
    javascript_result=0
    for index,group in enumerate(quiz.locator('fieldset').all(),1):
        assert group.locator('.quiz-letter').all_text_contents() == list('ABCD')
        first=group.locator('input').first
        javascript_result += answers[first.get_attribute('name')] == 0
        group.locator('.quiz-option').first.click()
        expect(first).to_be_checked()
        expect(progress).to_have_attribute('aria-valuenow',str(index))
    quiz.locator('button[type=submit]').click()
    expect(quiz.locator('.quiz-score')).to_have_text(f'{javascript_result} / 5')
    expect(quiz.locator('[data-feedback=correct]')).to_have_count(5)
    expect(quiz.locator('[data-feedback=incorrect]')).to_have_count(5-javascript_result)
    expect(quiz.locator('.quiz-result')).to_be_focused()
    expect(quiz.locator('input:disabled')).to_have_count(20)
    assert sum(path.endswith('Trofeu_Quiz_Challenge_2026.json') for _,path in requests)==1
    page.reload()
    quiz.locator('summary').click()
    expect(quiz.locator('.quiz-score')).to_have_text(f'{javascript_result} / 5')
    assert all(method=='GET' or path=='/api/audiencia/visita' for method,path in requests)
    assert not errors,errors
    print(engine+': cinco idiomas, cinco tamaños, carga diferida, puntuación persistente y recuperación tras 429')
    page.unroute('**/*',route)
    page.context.set_offline(True)
    assert page.evaluate('navigator.onLine') is False
    try:
        page.reload(timeout=5000)
    except Error as error:
        failure = str(error)
        assert ('INTERNET_DISCONNECTED' in failure or 'offline' in failure.lower()
                or (engine=='WebKit' and failure.startswith('Page.reload: WebKit encountered an internal error'))), error
    else:
        raise AssertionError('The fixture unexpectedly provided a cold offline reload')
    print(engine+': calendario consultable en pestaña abierta sin red; recarga offline no disponible')
    page.close()

with sync_playwright() as pw:
    if os.environ.get('TROFEU_BROWSER')!='webkit':
        with pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) as browser:
            run(browser,'Chromium')
    if os.environ.get('TROFEU_BROWSER')=='webkit' or Path(pw.webkit.executable_path).exists():
        with pw.webkit.launch() as browser:
            run(browser,'WebKit')
