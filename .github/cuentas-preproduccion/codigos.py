"""Verify and repackage the existing eleven credentials without an Auth Admin key."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
from urllib.request import build_opener

from aprovisionar import CheckFailed, NoRedirect, RENDER, check_account, encrypt, http, inventory, mask, require
from certificar import session, unlock

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'planificador'))
from codigo_acceso import encode


def config():
    values = os.environ.pop('TROFEU_PREPROD_CODE_INPUT', '').splitlines()
    for line in values:
        mask(line)
    require(len(values)==2 and all(values) and len(values[1])>=32,
            'Falta el secreto de dos líneas: invitación y frase de cifrado. No se requiere clave administrativa.')
    return values


def code_login(opener, account):
    result = http(opener, RENDER, '/sandbox/auth/v1/token', headers={'Origin':RENDER},
                  value={'code':account['code']}, stage='Inicio con código personal')
    mask(result['access_token'])
    require(result['user']['id']==account['user_id'], 'El código autenticó otra cuenta.')
    return {'Authorization':'Bearer '+result['access_token'],'Origin':RENDER}


def main():
    invitation, phrase = config()
    accounts = unlock(phrase)
    require(sum(a['role']=='field_operator' for a in accounts)==9
            and sum(a['role']=='admin' for a in accounts)==2,'Dotación inesperada.')
    for account in accounts:
        mask(account['email'])
        account['code'] = encode(account['email'],account['password'])
        mask(account['code'])

    public = build_opener(NoRedirect())
    http(public, RENDER, '/api/publico', status=401, stage='Impedir lectura sin invitación')
    private = session(invitation)
    before, picks = inventory(private)
    http(private, RENDER, '/sandbox/auth/v1/token', headers={'Origin':RENDER},
         value={'code':'incorrecto'},status=401,stage='Rechazar código malformado')
    def verify(account):
        def sign_in(opener, row):
            headers = code_login(opener, row)
            http(opener, RENDER, '/api/escudos', headers=headers, value={}, status=403,
                 stage='Denegar edición de escudos a perfiles operativos')
            return headers

        check_account(account, picks, invitation, sign_in)

    with ThreadPoolExecutor(max_workers=11) as pool:
        list(pool.map(verify, accounts))
    require(inventory(private)[0]==before,'Cambió el inventario deportivo.')
    print('Once accesos por código, permisos por campo, revocación y recuperación HTTPS comprobados.',flush=True)
    records = [{field: a[field] for field in ('label','role','pitch_id','code')} for a in accounts]
    encrypt(records, phrase)
    print('Archivo de códigos cifrado y descifrado de verificación correcto.',flush=True)


if __name__=='__main__':
    os.umask(0o077)
    try:
        main()
    except CheckFailed as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit('Fallo interno en el ensayo de códigos: '+type(exc).__name__)
