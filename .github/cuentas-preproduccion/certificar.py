"""Verify the stored encrypted artifact, live profiles and natural session expiry."""
import base64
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
from time import sleep, time
from urllib.request import HTTPCookieProcessor, build_opener
from uuid import UUID

from aprovisionar import (
    CheckFailed, NoRedirect, PROFILE, RENDER, SUPABASE, get_config, http,
    inventory, invite, login, mask, require,
)


def decrypt_accounts(path,phrase):
    require(0<path.stat().st_size<=65536,'Tamaño del fichero cifrado inesperado.')
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(['gpg','--homedir',home,'--batch','--pinentry-mode','loopback',
                                 '--passphrase-fd','0','--decrypt',str(path)],
                                input=(phrase+'\n').encode(),capture_output=True,timeout=20)
    require(result.returncode==0,'No se pudo descifrar el artefacto con su frase custodiada.')
    return result.stdout


def unlock(phrase):
    path = Path(os.environ['RUNNER_TEMP'])/'credencial-cifrada'/'cuentas.json.gpg'
    rows = json.loads(decrypt_accounts(path,phrase))
    require(len(rows)==len({a['user_id'] for a in rows})==11,'La dotación del artefacto no contiene 11 identidades distintas.')
    for row in rows:
        mask(row['password'])
    print('Artefacto original descifrado y estructura de las once identidades comprobada.',flush=True)
    return rows


def session(invitation):
    opener = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    invite(opener,invitation)
    return opener


def close(opener,headers):
    http(opener,RENDER,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cerrar sesión')


def deny_foreign(account, invitation, picks):
    opener = session(invitation)
    headers = login(opener,account)
    try:
        # Invalid status and revision make the test non-mutating even if a guard regresses.
        for pitch,mid in picks.items():
            direct = '/sandbox/rest/v1/rpc/operator_match_status'
            own = account['role']=='admin' or pitch==account['pitch_id']
            http(opener,RENDER,direct,headers=headers,
                 value={'p_match_id':mid,'p_status':'estado_inexistente','p_updated_at':'revision_inexistente'},
                 status=(409,422) if own else 403,stage='Denegar cambio ajeno o revisión inválida')
    finally:
        close(opener,headers)


def role_tests(rows, key, invitation):
    private = session(invitation)
    before,picks = inventory(private)
    with ThreadPoolExecutor(max_workers=11) as pool:
        list(pool.map(lambda a:deny_foreign(a,invitation,picks),rows))
    print('99 peticiones de escritura no mutantes: 72 denegadas por campo y 27 por revisión o estado inválido.',flush=True)

    batch = os.environ.get('GITHUB_RUN_ID','')
    require(re.fullmatch('[0-9]+',batch),'ID de ejecución inválido.')
    admin = build_opener(NoRedirect())
    auth_headers = {'apikey':key}
    extra = []
    try:
        for i,role in enumerate(('competition','communication','advertising','superadmin'),1):
            email = f'perfil-{batch}-{i}@trofeu.example.invalid'
            password = secrets.token_urlsafe(27)
            mask(password)
            row = http(admin,SUPABASE,'/auth/v1/admin/users',headers=auth_headers,
                       value={'email':email,'password':password,'email_confirm':True},
                       status=(200,201),stage='Crear perfil ficticio temporal')
            extra.append({'user_id':str(UUID(row['id'])),'email':email,'password':password,'role':role})
        print('Cuatro perfiles temporales listos para vincular por el conector.',flush=True)
        for account in extra:
            opener = session(invitation)
            headers = login(opener,account)
            for _ in range(75):
                profile = http(opener,RENDER,PROFILE,headers=headers,status=(200,403,401),stage='Esperar perfil SQL')
                if profile==[{'user_id':account['user_id'],'role':account['role']}]:
                    break
                sleep(4)
            else:
                raise CheckFailed('No se confirmó la vinculación de perfiles.')
            role = account['role']
            sport = role in ('competition','superadmin')
            http(opener,RENDER,'/api/planificador/competition',headers=headers,
                 status=200 if sport else 403,stage='Control de competición por perfil')
            content = http(opener,RENDER,'/api/organizacion/contenidos',headers=headers,
                 status=403 if role=='competition' else 200,stage='Control de contenidos por perfil')
            if role in ('communication','advertising'):
                allowed = ('news','notice') if role=='communication' else ('sponsor','advertisement')
                require(all(x['kind'] in allowed for x in content),'Se observaron contenidos de otro perfil.')
                forbidden = 'sponsor' if role=='communication' else 'news'
                http(opener,RENDER,'/api/organizacion/contenidos',headers=headers,
                     value={'kind':forbidden},status=403,stage='Denegar escritura de otro perfil')
            http(opener,RENDER,'/api/plantillas/template',headers=headers,
                 status=200 if role=='superadmin' else 403,stage='Control de plantillas por perfil')
            close(opener,headers)
        require(inventory(private)[0]==before,'El inventario deportivo cambió durante los ensayos.')
        print('Los seis perfiles pasaron las comprobaciones HTTPS de su alcance; inventario idéntico.',flush=True)
    finally:
        failures = 0
        for account in extra:
            try:
                http(admin,SUPABASE,'/auth/v1/admin/users/'+account['user_id'],headers=auth_headers,
                     method='DELETE',status=(200,204),stage='Retirar perfil ficticio temporal')
            except CheckFailed:
                failures += 1
        require(failures==0,'Quedaron perfiles temporales pendientes de retirar.')
        print(f'Perfiles temporales retirados de Auth: {len(extra)}.',flush=True)


def expire(rows, invitation):
    account = next(a for a in rows if a['role']=='field_operator')
    opener = session(invitation)
    headers = login(opener,account)
    http(opener,RENDER,PROFILE,headers=headers,stage='Sesión vigente antes de caducar')
    encoded = headers['Authorization'].split('.')[1]
    claims = json.loads(base64.urlsafe_b64decode(encoded+'='*(-len(encoded)%4)))
    remaining = int(claims['exp']-time())
    require(0<remaining<=4200,'El TTL observado excede la ventana de certificación.')
    print(f'Sesión válida; espera programada hasta su caducidad natural ({remaining} segundos).',flush=True)
    sleep(remaining+12)
    http(opener,RENDER,PROFILE,headers=headers,status=401,stage='Rechazo de token caducado naturalmente')
    renewed = login(opener,account)
    response = http(opener,RENDER,PROFILE,headers=renewed,stage='Recuperar tras caducidad natural')
    require(response==[{'user_id':account['user_id'],'role':account['role']}],'Perfil cambiado en la nueva sesión.')
    close(opener,renewed)
    print('Caducidad natural comprobada por HTTPS: 401 y nueva autenticación válida.',flush=True)


if __name__=='__main__':
    os.umask(0o077)
    try:
        key, invitation, phrase = get_config(os.environ.pop('TROFEU_PREPROD_AUTH_INPUT',''))
        rows = unlock(phrase)
        del phrase
        if sys.argv[1]=='perfiles':
            role_tests(rows,key,invitation)
        elif sys.argv[1]=='caducidad':
            del key
            expire(rows,invitation)
        else:
            raise CheckFailed('Modo no previsto')
    except CheckFailed as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Fallo interno. Se omitió el diagnóstico privado.')
