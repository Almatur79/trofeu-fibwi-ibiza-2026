"""Authorized HTTPS checks for the official domain. No sporting writes."""
import os
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor
from http.cookiejar import CookieJar

from aprovisionar import CheckFailed, NoRedirect, PROFILE, http, mask, require

BASE = 'https://app.trofeuibiza.com'
WINDOW = '/api/organizacion/ventana-publica'
LOGIN = '/sandbox/auth/v1/token'
ORIGIN = {'Origin':BASE}


def credential(name):
    value = os.getenv(name,'').strip()
    mask(value)
    return value


def login(client, code):
    auth = http(client,BASE,LOGIN,headers=ORIGIN,value={'code':code},stage='Autenticación individual')
    mask(auth['access_token'])
    headers = {**ORIGIN,'Authorization':'Bearer '+auth['access_token']}
    roles = http(client,BASE,PROFILE,headers=headers,stage='Leer perfil real')
    require(len(roles)==1 and roles[0]['user_id']==auth['user']['id'],'Perfil real incoherente.')
    return headers, roles[0]['role']


def main():
    admin = credential('TROFEU_PREMIOS_ADMIN_CODE')
    operator = credential('TROFEU_GATEWAY_TEST_CODE')
    invitation = credential('TROFEU_GATEWAY_TEST_INVITATION')
    require(admin,'Falta una credencial autorizada de Dirección para conservar el acceso público.')
    anonymous = build_opener(NoRedirect())
    with anonymous.open(BASE+'/healthz',timeout=15) as health:
        candidate = health.headers.get('X-Trofeu-Individual-Login') == '1'
    if not candidate:
        require(invitation,'Falta la invitación para verificar el acceso de recuperación en la versión anterior.')
        previous = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
        http(previous,BASE,'/acceso',headers={**ORIGIN,'Content-Type':'application/x-www-form-urlencoded'},
             value=urlencode({'clave':invitation}).encode(),status=303,stage='Acceso de recuperación')
        headers, role = login(previous,admin)
        require(role in ('admin','superadmin'),'La credencial de recuperación no es de Dirección.')
        http(previous,BASE,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cerrar recuperación')
        print('::notice::Credencial de reapertura verificada en la versión anterior.',flush=True)
        return
    headers, role=login(anonymous,admin)
    require(role in ('admin','superadmin'),'Rol de Dirección incorrecto.')
    try:
        # Deploys reset the process-local public switch. Reopen using the
        # already authorized account while leaving its usual deadline intact.
        state=http(anonymous,BASE,'/api/publico',status=(200,401),stage='Estado público tras despliegue')
        if not state or 'matchCount' not in state:
            http(anonymous,BASE,WINDOW,headers=headers,method='POST',status=204,stage='Restablecer ventana pública')
        state=http(anonymous,BASE,'/api/publico',stage='Calendario público sin cookies')
        require(state['matchCount']==145 and len(state['teams'])==53,'Inventario público incorrecto.')
        http(anonymous,BASE,'/',stage='Portada pública sin cookies')
        http(anonymous,BASE,'/lib/acta-pendiente.mjs',stage='Módulo de actas sin cookies')
        management=http(anonymous,BASE,'/api/planificador/competition',headers=headers,stage='Panel de Dirección sin cookies')
        require(len(management['matches'])==145,'Calendario de Dirección incorrecto.')
        mutation='/sandbox/rest/v1/rpc/operator_match_status'
        http(anonymous,BASE,mutation,headers=ORIGIN,value={},status=401,stage='Impedir escritura anónima')
        http(anonymous,BASE,mutation,headers={**ORIGIN,'Authorization':'Bearer invalid-fixture'},value={},
             status=(401,403),stage='Impedir escritura con token inválido')
        print('::notice::Portada e inventario públicos; Dirección por HTTPS sin invitación; escrituras anónimas rechazadas.',flush=True)
    finally:
        http(anonymous,BASE,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cerrar sesión de Dirección')
    require(operator,'Falta una credencial autorizada de responsable de campo.')
    clean = build_opener(NoRedirect())
    field,role=login(clean,operator)
    try:
        require(role=='field_operator','Rol del responsable incorrecto.')
        fields={row['pitch_id'] for row in http(clean,BASE,'/sandbox/rest/v1/field_assignments',headers=field,stage='Campo asignado')}
        require(len(fields)==1,'Asignación de campo inesperada.')
        for own in (True,False):
            match=next(row for row in management['matches'] if (row['pitch_id'] in fields)==own)
            http(clean,BASE,'/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+match['id']}),
                 headers=field,status=200 if own else 403,stage='Lectura de acta y aislamiento de campo')
        print('::notice::Responsable autenticado sin cookies; acta propia 200 y ajena 403.',flush=True)
    finally:
        http(clean,BASE,'/sandbox/auth/v1/logout',headers=field,value={},status=204,stage='Cerrar sesión de campo')


def audit_available_accounts():
    """Only log coverage. Never print identities, codes or session tokens."""
    from verificar_145 import config, encrypted_config
    raw=os.getenv('TROFEU_PREPROD_145_TEST_INPUT','')
    archive=os.getenv('TROFEU_PREPROD_145_GPG','')
    try:
        _, accounts=encrypted_config(raw,archive) if archive else config(raw)
    except CheckFailed:
        print('::notice::Paquete protegido de 11 cuentas no disponible para el cotejo individual.',flush=True)
        return
    admin=credential('TROFEU_PREMIOS_ADMIN_CODE')
    candidates=[(row['code'],row['role'],row['pitch']) for row in accounts]
    if admin and all(code!=admin for code,_,_ in candidates):
        candidates.append((admin,None,None))
    fields=set()
    managers=set()
    failures=0
    for code,expected,pitch in candidates:
        client=build_opener(NoRedirect())
        headers=None
        try:
            headers,role=login(client,code)
            require(not expected or expected==role,'Rol distinto al esperado.')
            profile=http(client,BASE,PROFILE,headers=headers,stage='Identidad autenticada')[0]
            if role=='field_operator':
                assigned={row['pitch_id'] for row in http(client,BASE,'/sandbox/rest/v1/field_assignments',
                                                           headers=headers,stage='Asignación de campo')}
                require(assigned=={pitch},'Campo distinto al esperado.')
                fields.add(pitch)
            elif role in ('admin','superadmin'):
                managers.add(profile['user_id'])
        except (CheckFailed, KeyError, ValueError):
            failures+=1
        finally:
            if headers:
                http(client,BASE,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cerrar verificación')
    print(f'::notice::Cotejo individual: {len(fields)}/9 campos, {len(managers)}/3 administraciones; {failures} intentos rechazados o incoherentes.',flush=True)


def browsers():
    from playwright.sync_api import expect, sync_playwright
    from urllib.request import urlopen
    with urlopen(BASE+'/healthz',timeout=15) as health:
        if health.headers.get('X-Trofeu-Individual-Login') != '1':
            return
    profiles = [
        ('Dirección', credential('TROFEU_PREMIOS_ADMIN_CODE'), 'Panel privado'),
        ('Campo', credential('TROFEU_GATEWAY_TEST_CODE'), 'Responsable de campo'),
    ]
    with sync_playwright() as pw:
        for engine, device_name in ((pw.chromium,'Pixel 7'),(pw.webkit,'iPhone 13')):
            with engine.launch() as browser:
                for label, code, panel in profiles:
                    require(code, 'Falta una credencial autorizada de '+label+'.')
                    with browser.new_context(**pw.devices[device_name]) as context:
                        require(not context.cookies(),'El contexto no empezó vacío.')
                        page=context.new_page()
                        page.goto(BASE+'/',wait_until='domcontentloaded',timeout=30000)
                        expect(page.locator('#total-matches')).to_have_text('145',timeout=20000)
                        require(page.evaluate("typeof accessTimeoutMs !== 'undefined' && accessTimeoutMs === 18000"),
                                'El navegador no recibió la versión con tiempo límite.')
                        require(page.evaluate(""" + '"""' + """() => {
                            const original = Object.getOwnPropertyDescriptor(AbortSignal,'timeout');
                            try{
                                Object.defineProperty(AbortSignal,'timeout',{value:undefined,configurable:true});
                                return networkDeadline(5) instanceof AbortSignal;
                            }finally{
                                if(original)Object.defineProperty(AbortSignal,'timeout',original);
                                else delete AbortSignal.timeout;
                            }
                        }""" + '"""' + """),'Falta la alternativa de plazo en la versión publicada.')
                        welcome=page.locator('.welcome-enter')
                        if welcome.is_visible():
                            welcome.click()
                        page.locator('#nav > button').last.click()
                        page.locator('.more-screen').get_by_role('button',name='Acceso organización').click()
                        page.get_by_label('Código personal').fill(code)
                        page.get_by_role('button',name='Iniciar sesión').click()
                        expect(page.get_by_role('heading',name=panel,exact=True)).to_be_visible(timeout=20000)
                        if label=='Campo':
                            page.locator('select[aria-label="Partido de mi campo"] option[value]:not([value=""])').first.wait_for(
                                state='attached',timeout=20000)
                        require(not any(c['name']=='__Host-trofeu-ensayo' for c in context.cookies()),
                                'Se creó la cookie de invitación.')
                        page.get_by_role('button',name='Cerrar sesión',exact=True).click()
                        print(f'::notice::{device_name}, {label}: panel visible, versión con plazo y sin cookie de invitación.',flush=True)


if __name__=='__main__':
    try:
        if os.getenv('TROFEU_ACCESO_BROWSER')=='1':
            browsers()
        else:
            main()
            audit_available_accounts()
    except Exception as exc:
        raise SystemExit(str(exc) if isinstance(exc,CheckFailed) else type(exc).__name__) from None
