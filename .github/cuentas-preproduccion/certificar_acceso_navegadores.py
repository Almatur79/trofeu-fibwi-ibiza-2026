"""Verify clean external browser sessions against the official HTTPS domain."""
import os
from time import monotonic

from aprovisionar import mask, require
from playwright.sync_api import sync_playwright

BASE = 'https://app.trofeuibiza.com'


def check(browser, engine, invitation):
    context = browser.new_context(viewport={'width':390,'height':844}, has_touch=True)
    require(not context.cookies(), 'El contexto debe empezar sin cookies.')
    page = context.new_page()
    downloads = []
    page.on('download',lambda event:downloads.append(True))
    initial = page.goto(BASE+'/',wait_until='domcontentloaded')
    require(initial.status in (200,401) and page.get_by_role('heading',name='Acceso privado').is_visible(),
            'La entrada anónima no mostró el formulario.')
    field = page.get_by_label('Clave de invitación')
    enter = page.get_by_role('button',name='Entrar')
    field.fill('entrada-de-prueba-intencionadamente-invalida')
    with page.expect_response(lambda r:r.url==BASE+'/acceso' and r.request.method=='POST') as failure:
        enter.click()
    require(failure.value.status==401,'La invitación incorrecta debe devolver 401.')
    require(failure.value.headers.get('content-type','').startswith('text/html'),'El error de invitación debe ser HTML.')
    require(not downloads and not context.cookies() and
            'Invitación inválida' in page.get_by_role('alert').inner_text(),
            'La entrada errónea debe permitir reintentar sin descarga ni sesión.')
    field.fill(' '+invitation+'\u00a0')
    with page.expect_response(lambda r:r.url==BASE+'/acceso' and r.request.method=='POST') as success:
        enter.click()
    require(success.value.status==303 and success.value.headers.get('location')=='/',
            'La invitación válida debe redirigir a la portada del mismo sitio.')
    page.wait_for_url(BASE+'/',wait_until='domcontentloaded')
    cookies=context.cookies()
    require(len(cookies)==1 and cookies[0]['name']=='__Host-trofeu-ensayo' and
            cookies[0]['domain']=='app.trofeuibiza.com' and cookies[0]['path']=='/' and
            cookies[0]['secure'] and cookies[0]['httpOnly'] and cookies[0]['sameSite']=='Strict',
            'La cookie privada no tiene el ámbito o las protecciones esperadas.')
    durations=[]
    for _ in range(3):
        start=monotonic()
        result=page.request.get(BASE+'/api/publico')
        durations.append(round((monotonic()-start)*1000))
        require(result.status==200,'La nueva sesión no recibió el calendario.')
        state=result.json()
        require(state['matchCount']==145 and len(state['teams'])==53,'Inventario inesperado.')
    print(f'::notice::{engine}: tres lecturas de inventario HTTPS en ms: {durations}.',flush=True)
    require(not downloads,'El acceso no debe producir descargas.')
    context.close()
    with browser.new_context() as another:
        require(another.request.get(BASE+'/api/publico').status==401,
                'Otro contexto sin sesión no debe recibir el calendario.')
    print(f'::notice::{engine}: contexto limpio, error HTML 401 sin descarga, invitación pegada 303, cookie estricta, calendario 145/53 y segundo contexto bloqueado.',flush=True)


def main():
    invitation=os.getenv('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    require(invitation,'Falta la invitación autorizada de preproducción.')
    mask(invitation)
    with sync_playwright() as playwright:
        for engine in ('chromium','webkit'):
            with getattr(playwright,engine).launch() as browser:
                check(browser,engine,invitation)


if __name__=='__main__':
    from aprovisionar import CheckFailed
    try:
        main()
    except Exception as error:
        print('::error::'+(str(error) if isinstance(error,CheckFailed) else type(error).__name__),flush=True)
        raise SystemExit(1) from None
