"""Read-only post-deployment checks for the two authorized HTTPS domains."""
from http.cookiejar import CookieJar
import os
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener

from aprovisionar import CheckFailed, NoRedirect, PROFILE, RENDER, http, mask, require
from verificar_145 import config, encrypted_config, mask_strings

DOMAINS = ('https://app.trofeuibiza.com', RENDER)


def probe(base, invitation, accounts):
    anon = build_opener(NoRedirect())
    other = next(domain for domain in DOMAINS if domain != base)
    http(anon, base, '/healthz', stage='Salud')
    http(anon, base, '/acceso', stage='Formulario de acceso')
    http(anon, base, '/acceso', headers={'Origin':other}, value=b'', status=403, stage='Origen cruzado')
    http(anon, base, '/acceso', headers={'Origin':base}, value=b'', status=400, stage='Origen propio')
    for path in ('/api/organizacion/premios', '/sandbox/rest/v1/players'):
        http(anon, base, path, status=401, stage='Ruta privada anónima')
    public = http(anon, base, '/api/publico', status=(200,401), stage='Calendario anónimo')
    if public and 'matchCount' in public:
        require(public['matchCount']==145 and len(public['teams'])==53,'Inventario público incorrecto.')
        require(not {'players','coaches','votes','matchEvents'} & public.keys(),'El inventario público contiene datos reservados.')
        print(f'::notice::{base}: calendario anónimo HTTP 200 y rutas privadas HTTP 401.',flush=True)
    else:
        print(f'::notice::{base}: acceso anónimo cerrado; formulario 200, origen cruzado 403.',flush=True)
    require(invitation,'Falta la invitación autorizada para comprobar el inventario privado.')
    opener = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    http(opener, base, '/acceso', headers={'Origin':base,'Content-Type':'application/x-www-form-urlencoded'},
         value=urlencode({'clave':invitation}).encode(), status=303, stage='Invitación privada')
    state = http(opener, base, '/api/publico', stage='Inventario privado')
    require(state['matchCount']==145 and len(state['teams'])==53,'Inventario privado incorrecto.')
    print(f'::notice::{base}: invitación e inventario 145/53 HTTPS verificados.',flush=True)
    roles=set()
    for account in accounts:
        auth=http(opener,base,'/sandbox/auth/v1/token',headers={'Origin':base},
                  value={'code':account['code']},stage='Autenticación real')
        mask_strings(auth)
        headers={'Origin':base,'Authorization':'Bearer '+auth['access_token']}
        try:
            profile=http(opener,base,PROFILE,headers=headers,stage='Perfil')
            require(len(profile)==1 and profile[0]['user_id']==auth['user']['id'],'Perfil incoherente.')
            role=profile[0]['role']
            require(role in ('admin','field_operator') and role==account.get('role',role),'Rol inesperado.')
            if role=='admin':
                view=http(opener,base,'/api/planificador/competition',headers=headers,stage='Calendario de Dirección')
                require(len(view['matches'])==145,'Inventario de Dirección incorrecto.')
            else:
                fields={row['pitch_id'] for row in http(opener,base,'/sandbox/rest/v1/field_assignments',
                                                        headers=headers,stage='Asignación de campo')}
                require(len(fields)==1,'Asignación inesperada.')
                for own in (True,False):
                    match=next(row for row in state['matches'] if (row['pitch_id'] in fields)==own)
                    http(opener,base,'/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+match['id']}),
                         headers=headers,status=200 if own else 403,stage='Ámbito de acta')
            roles.add(role)
            print(f'::notice::{base}: perfil {role} verificado.',flush=True)
        finally:
            http(opener,base,'/sandbox/auth/v1/logout',headers=headers,value={},status=204,stage='Cerrar sesión')
    return roles


def main():
    invitation=os.getenv('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    operator=os.getenv('TROFEU_GATEWAY_TEST_CODE','').strip()
    admin=os.getenv('TROFEU_PREMIOS_ADMIN_CODE','').strip()
    raw=os.getenv('TROFEU_PREPROD_145_TEST_INPUT','')
    archive=os.getenv('TROFEU_PREPROD_145_GPG','')
    for value in (invitation,operator,admin,raw,archive):
        for line in value.splitlines():
            mask(line)
    accounts=[]
    if raw:
        try:
            invitation,all_accounts=encrypted_config(raw,archive) if archive else config(raw)
            accounts=[next(a for a in all_accounts if a['role']==role) for role in ('admin','field_operator')]
        except CheckFailed:
            print('::notice::Paquete temporal no utilizable; se comprueban los perfiles con credenciales autorizadas disponibles.',flush=True)
    if not accounts:
        accounts=[{'code':code,'role':role} for code,role in ((operator,'field_operator'),(admin,'admin')) if code]
    results=[]
    for base in DOMAINS:
        try:
            results.append(probe(base,invitation,accounts))
        except Exception as error:
            message=str(error) if isinstance(error,CheckFailed) else type(error).__name__
            print(f'::error::{base}: {message}',flush=True)
    require(len(results)==2,'No se completaron ambos dominios.')
    require(all(roles=={'admin','field_operator'} for roles in results),
            'Falta una credencial autorizada de Dirección u operador para completar ambos dominios.')


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print('::error::'+(str(error) if isinstance(error,CheckFailed) else type(error).__name__),flush=True)
        raise SystemExit(1) from None
