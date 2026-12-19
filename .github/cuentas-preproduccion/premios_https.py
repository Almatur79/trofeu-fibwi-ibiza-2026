"""Read-only HTTPS checks for awards. No ballot or result writes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import hmac
import os
import sys
from time import monotonic, sleep
from urllib.parse import urlencode
from urllib.request import build_opener

from aprovisionar import CheckFailed, NoRedirect, PROFILE, RENDER, http, mask, require
from certificar import close, session
from demo_smoke import CONTEXT, get as demo_get, opener as demo_opener
from verificar_145 import encrypted_config, mask_strings


def main():
    report = '/api/organizacion/premios'
    ballot = '/api/organizacion/voto-rival'
    for path in (report, ballot):
        http(build_opener(NoRedirect()), RENDER, path, status=401, stage='Premios sin invitación')
    print('::notice::HTTPS sin invitación: ambas rutas de premios denegadas.', flush=True)
    invitation = os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION', '').strip()
    code = os.environ.pop('TROFEU_GATEWAY_TEST_CODE', '').strip()
    admin_code = os.environ.pop('TROFEU_PREMIOS_ADMIN_CODE', '').strip()
    raw = os.environ.pop('TROFEU_PREPROD_145_TEST_INPUT', '')
    archive = os.environ.pop('TROFEU_PREPROD_145_GPG', '')
    for secret in (invitation, code, admin_code, raw, archive):
        for line in secret.splitlines():
            mask(line)
    accounts = []
    if raw and archive:
        invitation, all_accounts = encrypted_config(raw, archive)
        accounts = [next(a for a in all_accounts if a['role'] == role)
                    for role in ('admin','field_operator')]
    elif code:
        accounts = [{'code':code}]
    if admin_code and not any(a.get('role')=='admin' for a in accounts):
        accounts.append({'code':admin_code,'role':'admin'})
    require(invitation, 'La denegación sin invitación pasó. Falta la invitación para comprobar sesiones.')
    demo = demo_opener()
    token = hmac.new(invitation.encode(), CONTEXT.encode(), hashlib.sha256).hexdigest()
    mask(token)
    if demo_get(demo, '/demostracion/'+token)[0]==200:
        demo_status=demo_get(demo, '/api/publico')[0]
        if demo_status in (429,503):
            print(f'La demostración recibió HTTP {demo_status} antes del reintento.',flush=True)
            sleep(6)
            demo_status=demo_get(demo, '/api/publico')[0]
        require(demo_status==200, f'Demostración sin calendario: HTTP {demo_status}.')
        for path in (report, ballot):
            require(demo_get(demo, path)[0]==403, 'La demostración debe denegar premios.')
        print('::notice::HTTPS de demostración: premios denegados.', flush=True)
    else:
        print('La invitación de demostración no está disponible en esta ejecución.', flush=True)
    probe = session(invitation)
    http(probe, RENDER, report, status=401, stage='Invitado sin sesión')
    for concurrency in (1, 2, 4):
        readers = [session(invitation) for _ in range(concurrency)]
        def read(reader):
            begin = monotonic()
            data = http(reader, RENDER, '/api/publico', stage='Calendario concurrente')
            require(data['matchCount']==145 and len(data['teams'])==53, 'Inventario inesperado bajo concurrencia.')
            return round((monotonic()-begin)*1000)
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            durations = list(executor.map(read, readers))
        print(f'::notice::Preproducción HTTPS: {concurrency}/{concurrency} lecturas de calendario al primer intento, máximo {max(durations)} ms.', flush=True)
    catalogue = http(probe, RENDER, '/api/publico', stage='Inventario HTTPS')
    require(catalogue['matchCount']==145 and len(catalogue['teams'])==53, 'Inventario inesperado.')
    verified = set()
    for account in accounts:
        opener = session(invitation)
        auth = http(opener, RENDER, '/sandbox/auth/v1/token', headers={'Origin':RENDER},
                    value={'code':account['code']}, stage='Sesión de ensayo')
        mask_strings(auth)
        credentials = {'Authorization':'Bearer '+auth['access_token'],'Origin':RENDER}
        try:
            roles = http(opener, RENDER, PROFILE, headers=credentials, stage='Perfil')
            require(len(roles)==1 and roles[0]['user_id']==auth['user']['id'], 'Identidad incoherente.')
            role = roles[0]['role']
            require(role==account.get('role',role), 'Rol inesperado.')
            def match_path(match):
                return ballot+'?'+urlencode({'match':match['id']})
            if role == 'admin':
                value = http(opener, RENDER, report, headers=credentials, stage='Informe de Dirección')
                require(len(value['rankings'])==6, 'Deben existir seis clasificaciones.')
                http(opener, RENDER, match_path(catalogue['matches'][0]), headers=credentials, stage='Ficha desde Dirección')
            elif role == 'field_operator':
                fields = {a['pitch_id'] for a in http(opener, RENDER, '/sandbox/rest/v1/field_assignments',
                                                       headers=credentials, stage='Asignación')}
                require(len(fields)==1, 'Asignación inesperada.')
                own = next(m for m in catalogue['matches'] if m['pitch_id'] in fields)
                other = next(m for m in catalogue['matches'] if m['pitch_id'] not in fields)
                http(opener, RENDER, match_path(own), headers=credentials, stage='Ficha asignada')
                http(opener, RENDER, match_path(other), headers=credentials, status=403, stage='Ficha ajena')
                http(opener, RENDER, report, headers=credentials, status=403, stage='Informe denegado')
            else:
                raise CheckFailed('El ensayo requiere operador o Dirección.')
            verified.add(role)
            print('::notice::HTTPS verificado para '+role, flush=True)
        finally:
            close(opener, credentials)
    require(verified=={'admin','field_operator'}, 'Falta verificar al menos uno de Dirección y responsable de campo.')


if __name__ == '__main__':
    try:
        main()
    except CheckFailed as exc:
        print('::error::'+str(exc), flush=True)
        sys.exit(1)
    except Exception as exc:
        print('::error::Fallo interno en el ensayo HTTPS: '+type(exc).__name__, flush=True)
        sys.exit(1)
