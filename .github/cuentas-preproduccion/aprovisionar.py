"""One-shot setup and read-only sporting smoke tests for private preproduction."""
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import (
    HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener,
)
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
SUPABASE = 'https://xlazediodcplxnkusakb.supabase.co'
RENDER = 'https://trofeu-ibiza-preproduccion.onrender.com'
APP_FIELDS = {'antoni':'antoni-0','canto-0':'canto-0','josep-0':'josep-0',
              'kiko1':'kiko-1','kiko2':'kiko-2','putxet1':'putxet-1','putxet2':'putxet-2',
              'rafel1':'rafel-1','rafel2':'rafel-2'}
PROFILE = '/sandbox/rest/v1/user_roles'
RPC = '/sandbox/rest/v1/rpc/can_manage_match'


class CheckFailed(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def require(result, reason):
    if not result:
        raise CheckFailed(reason)


def mask(value):
    if value and os.environ.get('GITHUB_ACTIONS')=='true':
        escaped = value.replace('%','%25').replace('\r','%0D').replace('\n','%0A')
        print('::add-mask::'+escaped,flush=True)


def get_config(value):
    lines = value.splitlines()
    for line in lines:
        mask(line)
    require(len(lines) == 3 and all(lines), 'El secreto requiere tres líneas no vacías.')
    key, invitation, phrase = lines
    require(key.startswith('sb_secret_'), 'La primera línea debe ser la clave secreta nueva del proyecto de pruebas.')
    require(len(phrase) >= 32 and phrase not in lines[:2], 'La frase de cifrado debe ser independiente y tener al menos 32 caracteres.')
    return key, invitation, phrase


def http(opener, base, path, *, headers=None, value=None, method=None, status=200, stage):
    headers = dict(headers or {})
    data = value
    if isinstance(value, dict):
        data = json.dumps(value).encode()
        headers['Content-Type'] = 'application/json'
    req = Request(base + path, data=data, headers=headers, method=method)
    try:
        try:
            response = opener.open(req, timeout=30)
        except HTTPError as exc:
            response = exc
        with response:
            expected = (status,) if isinstance(status,int) else status
            require(response.code in expected, f'{stage}: HTTP {response.code}, se esperaba {status}.')
            raw = response.read()
            return json.loads(raw) if raw and response.headers.get('Content-Type','').startswith('application/json') else None
    except (URLError, TimeoutError, ValueError):
        raise CheckFailed(f'{stage}: transporte o respuesta inválida.') from None



def invite(opener, invitation):
    http(opener,RENDER,'/acceso',headers={'Origin':RENDER,'Content-Type':'application/x-www-form-urlencoded'},
         value=urlencode({'clave':invitation}).encode(),status=303,stage='Invitación privada')


def login(opener, account):
    result = http(opener,RENDER,'/sandbox/auth/v1/token',headers={'Origin':RENDER},
                  value={'email':account['email'],'password':account['password']},stage='Inicio de sesión')
    require(result['user']['id'] == account['user_id'], 'Supabase Auth devolvió otra identidad.')
    mask(result['access_token'])
    return {'Authorization':'Bearer '+result['access_token'],'Origin':RENDER}


def check_account(account, picks, invitation, sign_in=login):
    opener = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    invite(opener,invitation)
    headers = sign_in(opener,account)

    def verify_role(credentials):
        rows = http(opener,RENDER,PROFILE,headers=credentials,stage='Lectura de perfil')
        require(rows == [{'user_id':account['user_id'],'role':account['role']}], 'Rol o identidad incorrectos.')

    verify_role(headers)
    for pitch,mid in picks.items():
        allowed = account['role']=='admin' or pitch==account['pitch_id']
        result = http(opener,RENDER,RPC,headers=headers,value={'p_match_id':mid},stage='Ámbito de gestión')
        require(result is allowed, 'Un perfil obtuvo un ámbito de gestión incorrecto.')
    own_pitch = account['pitch_id']
    if own_pitch:
        foreign = next(mid for pitch,mid in picks.items() if pitch!=own_pitch)
        for mid,status in ((picks[own_pitch],200),(foreign,403)):
            http(opener,RENDER,'/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+mid}),
                 headers=headers,status=status,stage='Lectura del acta')
    else:
        state = http(opener,RENDER,'/api/planificador/competition',headers=headers,stage='Control administrativo')
        require(len(state['matches'])==140, 'El administrador no recibió el inventario completo.')

    # Losing the local token must close private access; explicitly revoke the
    # old session, then verify that another session restores the same role.
    http(opener,RENDER,PROFILE,status=401,stage='Acceso sin sesión')
    http(opener,RENDER,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cierre de sesión')
    http(opener,RENDER,PROFILE,headers=headers,status=401,stage='Reutilización de sesión revocada')
    renewed = sign_in(opener,account)
    verify_role(renewed)
    http(opener,RENDER,'/sandbox/auth/v1/logout',headers=renewed,value={},status=204,stage='Cierre de sesión renovada')


def encrypt(accounts, passphrase):
    output = Path(os.environ['RUNNER_TEMP'])/'trofeu-cuentas'
    output.mkdir(mode=0o700)
    path = output/'cuentas.json.gpg'
    with tempfile.TemporaryDirectory() as home:
        args = ['gpg','--homedir',home,'--batch','--pinentry-mode','loopback','--passphrase-fd','0']
        with tempfile.TemporaryFile() as raw:
            raw.write(json.dumps(accounts,ensure_ascii=False,indent=2).encode())
            raw.seek(0)
            command = [*args,'--symmetric','--cipher-algo','AES256','--s2k-mode','3',
                       '--s2k-digest-algo','SHA512','--s2k-count','65011712','--output',str(path),f'/proc/self/fd/{raw.fileno()}']
            result = subprocess.run(command,input=(passphrase+'\n').encode(),capture_output=True,pass_fds=(raw.fileno(),))
            require(result.returncode==0, 'No se pudo cifrar el archivo de cuentas.')
        opened = subprocess.run([*args,'--decrypt',str(path)],input=(passphrase+'\n').encode(),capture_output=True)
        require(opened.returncode==0 and json.loads(opened.stdout)==accounts, 'El archivo cifrado no pasó la comprobación de descifrado.')
    require(path.stat().st_size<=65536,'El archivo cifrado supera el límite previsto.')


def inventory(opener):
    state = http(opener,RENDER,'/api/publico',stage='Inventario privado')
    require(state['matchCount']==140 and len(state['teams'])==51,'Inventario privado inesperado.')
    picks = {}
    for match in state['matches']:
        picks.setdefault(match['pitch_id'],match['id'])
    require(set(picks)==set(APP_FIELDS.values()),'Los campos difieren de la dotación aprobada.')
    return state['matches'],{pitch:picks[app_pitch] for pitch,app_pitch in APP_FIELDS.items()}


def wait_for_assignment(account, invitation):
    opener = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    invite(opener,invitation)
    headers = login(opener,account)
    expiry = monotonic()+420
    while monotonic()<expiry:
        result = http(opener,RENDER,PROFILE,headers=headers,status=(200,403,401),stage='Esperar la asignación SQL')
        if result == [{'user_id':account['user_id'],'role':account['role']}]:
            http(opener,RENDER,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,
                 stage='Cerrar sesión de comprobación de rol')
            return
        sleep(5)
    raise CheckFailed('No se confirmó la asignación dentro de la ventana autorizada.')


def main():
    key, invitation, phrase = get_config(os.environ.pop('TROFEU_PREPROD_AUTH_INPUT',''))
    confirmation = ROOT/'.github/cuentas-preproduccion/solicitud.txt'
    require(confirmation.read_text().strip()=='Portmany confirmado: Camp Municipal d’Esports de Sant Antoni',
            'Falta la confirmación física de Portmany en la solicitud.')
    opener = build_opener(NoRedirect())
    headers = {'apikey':key}
    private = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    invite(private,invitation)
    before,picks = inventory(private)
    dotacion = json.loads((ROOT/'docs/certificacion/puesta-en-marcha-privada/dotacion.json').read_text())
    pitches = {row['pitch_id']:row['campo'] for row in dotacion['operadores']}
    require(len(pitches)==9 and pitches.keys()==picks.keys(),'Los campos difieren de la dotación aprobada.')
    auth = http(opener,SUPABASE,'/auth/v1/admin/users?page=1&per_page=50',headers=headers,stage='Validar acceso Auth Admin')
    require(isinstance(auth,dict) and len(auth.get('users',[]))==1,
            'Hay identidades previas distintas de la situación inicial. No se realizará un alta duplicada.')
    batch = os.environ.get('GITHUB_RUN_ID','')
    require(re.fullmatch('[0-9]+',batch),'No se pudo identificar la ejecución autorizada de GitHub.')
    created = []
    try:
        slots = [('field_operator',p,name) for p,name in pitches.items()]
        slots += [('admin',None,f'Administración {i}') for i in (1,2)]
        for index,(role,pitch,name) in enumerate(slots,1):
            email = f'prueba-{batch}-{index}@trofeu.example.invalid'
            pwd = secrets.token_urlsafe(27)
            mask(pwd)
            user = http(opener,SUPABASE,'/auth/v1/admin/users',headers=headers,
                        value={'email':email,'password':pwd,'email_confirm':True},
                        status=(200,201),stage='Crear cuenta ficticia')
            uid = str(UUID(user['id']))
            created.append({'user_id':uid,'email':email,'password':pwd,'role':role,'pitch_id':pitch,'label':name})

        print('Identidades creadas. Lista la fase SQL separada.',flush=True)
        wait_for_assignment(created[0],invitation)
        with ThreadPoolExecutor(max_workers=11) as pool:
            list(pool.map(lambda account:check_account(account,picks,invitation),created))
        require(inventory(private)[0]==before,'Los partidos cambiaron durante las pruebas de sesión.')
        encrypt(created,phrase)
    except Exception:
        # Cleanup only identities returned by creation in this invocation.
        failed = 0
        for account in reversed(created):
            try:
                http(opener,SUPABASE,'/auth/v1/admin/users/'+account['user_id'],headers=headers,
                     method='DELETE',status=(200,204),stage='Revertir cuenta de esta ejecución')
            except CheckFailed:
                failed += 1
        print(f'Reversión Auth: {len(created)-failed} cuentas eliminadas, {failed} pendientes.',file=sys.stderr)
        raise
    print('Once sesiones concurrentes, 99 ámbitos de gestión, aislamiento de actas y 11 nuevas sesiones verificados.')
    print('Archivo de credenciales de prueba cifrado y descifrado correctamente.')


if __name__=='__main__':
    os.umask(0o077)
    try:
        main()
    except CheckFailed as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Fallo interno. Se omitieron datos privados del diagnóstico.')
