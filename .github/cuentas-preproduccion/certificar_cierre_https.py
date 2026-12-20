"""Verify what the private Render deploy actually serves. No sporting writes."""
import hashlib
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.request import build_opener
from time import sleep

from aprovisionar import CheckFailed, NoRedirect, RENDER, http, mask, require
from carga_privada import health
from certificar import session
from verificar_145 import encrypted_config
from verificar_copia import main as verify_snapshot


def main():
    anonymous = build_opener(NoRedirect())
    print(f'HTTPS /healthz: pasarela privada, {health()} ms',flush=True)
    for path in ('/', '/api/publico', '/api/organizacion/premios', '/api/planificador/competition',
                 '/api/plantilla-publicada', '/api/plantillas/existing', '/sandbox/rest/v1/players',
                 '/sandbox/rest/v1/match_events', '/api/organizacion/ventana-publica'):
        http(anonymous, RENDER, path, status=401, stage='Bloqueo sin invitación')
    http(anonymous, RENDER, '/', method='HEAD', status=401, stage='HEAD privado')
    print('HTTPS anónimo: HTTP 401 en nueve rutas GET (incluidas las de plantillas) y HEAD de portada.',flush=True)

    invitation=os.environ.get('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    if not invitation:
        raw=os.environ.get('TROFEU_PREPROD_145_TEST_INPUT','')
        encrypted=os.environ.get('TROFEU_PREPROD_145_GPG','')
        if raw and encrypted:
            invitation,_=encrypted_config(raw,encrypted)
    mask(invitation)
    require(invitation,'Falta la invitación de prueba para cotejar el contenido servido.')
    observer=session(invitation)
    expected=Path('index.html').read_text()
    expected=re.sub(r'https://[a-z0-9]+[.]supabase[.]co/(rest|auth)/v1/',r'/sandbox/\1/v1/',expected)
    expected=re.sub(r'sb_publishable_[A-Za-z0-9_-]+','',expected)
    with observer.open(RENDER+'/',timeout=25) as response:
        actual=response.read(2_000_001)
    injected=re.compile(rb'<script nonce="([A-Za-z0-9_-]+)">'
        rb'((?:window\.TROFEU_[A-Z_]+=(?:true|false);?)+)'
        rb'</script><script nonce="([A-Za-z0-9_-]+)">')
    boot=injected.search(actual)
    count=0
    if boot:
        _,flags,_=boot.groups()
        require(set(re.findall(rb'window\.(TROFEU_[A-Z_]+)=',flags))=={
            b'TROFEU_SANDBOX',b'TROFEU_INTEGRATED',b'TROFEU_PERSONAL_LOGIN',b'TROFEU_PERSONAL_LOGIN_TRIAL',
        },'El arranque del HTML contiene indicadores inesperados.')
        require(b'window.TROFEU_INTEGRATED=true' in flags,'El servicio HTTPS no está integrado.')
        actual,count=injected.subn(b'<script>',actual,count=1)
    else:
        bootstrap=re.search(rb'<script[^>]*>(window\.TROFEU_[^<]{0,450})</script>',actual)
        if bootstrap:
            print('Variables de arranque '+str(re.findall(rb'TROFEU_[A-Z_]+',bootstrap[1])),flush=True)
    expected_bytes=expected.encode()
    same_html=count==1 and actual==expected_bytes
    if not same_html:
        offset=next((i for i,(left,right) in enumerate(zip(actual,expected_bytes)) if left!=right),
                    min(len(actual),len(expected_bytes)))
        markers=('actaTimeoutMs=30000','Calendario y marcador aún no disponibles','nav-standings')
        print(f'HTML esperado={len(expected_bytes)} recibido={len(actual)} normalizaciones={count} primer byte distinto={offset}',flush=True)
        print('Marcadores de candidata: '+str([marker.encode() in actual for marker in markers]),flush=True)
        print('Indicadores de capas externas: '+str({
            name:needle in actual for name,needle in (
                ('cloudflare',b'/cdn-cgi/'),('render',b'render.com'),('demo',b'TROFEU_DEMO'),
                ('bypass',b'TROFEU_PREVIEW'),('doctype',b'<!doctype html>'),
            )}),flush=True)
    for path in ('lib/premios.mjs','lib/acta-pendiente.mjs','lib/quiz/quiz-ui.mjs'):
        with observer.open(RENDER+'/'+path,timeout=25) as response:
            require(response.read(400_001)==Path(path).read_bytes(),'El módulo HTTPS difiere de la candidata.')
    print('Tres módulos HTTPS verificados byte a byte. Despliegue esperado: dep-dcjodju1egvs73cbvdug (b6e6e84).',flush=True)
    if same_html:
        print('HTML verificado byte a byte; SHA-256 normalizado: '+hashlib.sha256(actual).hexdigest(),flush=True)
    code=os.environ.get('TROFEU_GATEWAY_TEST_CODE','')
    for attempt in range(2):
        try:
            os.environ['TROFEU_GATEWAY_TEST_INVITATION']=invitation
            os.environ['TROFEU_GATEWAY_TEST_CODE']=code
            verify_snapshot()
            break
        except HTTPError as error:
            with error:
                body=error.read(4096)
                source=('pasarela de copias' if b'Calendario temporalmente no disponible' in body
                        else 'pasarela de operaciones' if b'Servicio temporalmente no disponible' in body
                        else 'sin firma de la aplicación')
                retry_after=error.headers.get('Retry-After','')
            print(f'Copia HTTPS: HTTP {error.code} en intento {attempt+1}; origen {source}; '
                  f'Retry-After {retry_after if retry_after.isdecimal() else "no numérico"}.',flush=True)
            if error.code not in (429,503) or attempt:
                raise
            sleep(6)
    require(same_html,'El HTML HTTPS difiere de la candidata del repositorio.')


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        label=str(error) if isinstance(error,CheckFailed) else type(error).__name__
        raise SystemExit('Certificación HTTPS: '+label) from None
