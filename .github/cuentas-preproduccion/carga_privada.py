"""Conservative HTTPS check for the Render private gateway, without sports writes."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from time import monotonic,sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, build_opener

from aprovisionar import CheckFailed, NoRedirect, PROFILE, http, mask, require
from verificar_145 import compare, encrypted_config, mask_strings


RENDER = 'https://app.trofeuibiza.com'


def evidence(value):
    encoded=json.dumps(value)
    print(encoded,flush=True)
    if os.environ.get('GITHUB_ACTIONS')=='true':
        print('::notice::'+encoded,flush=True)


def health():
    began=monotonic()
    with build_opener(NoRedirect()).open(RENDER+'/healthz',timeout=95) as response:
        require(response.status==200 and response.headers.get('X-Trofeu-Gateway')=='private-v1',
                'El servicio HTTPS no está atendido por la pasarela privada.')
    return round((monotonic()-began)*1000,1)


def denied():
    http(build_opener(NoRedirect()),RENDER,'/api/publico',status=401,stage='Acceso al calendario sin invitación')


def main():
    first=health()
    denied()
    evidence({'pasarela_https':True,'primer_health_ms':first,'arranque_frio_controlado':False})
    raw=os.environ.pop('TROFEU_PREPROD_145_TEST_INPUT','')
    archive=os.environ.pop('TROFEU_PREPROD_145_GPG','')
    invitation=os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    operator=os.environ.pop('TROFEU_GATEWAY_TEST_CODE','').strip()
    for item in (invitation,operator):
        mask(item)
    if raw and archive and not invitation:
        invitation,accounts=encrypted_config(raw,archive)
        operator=next(a['code'] for a in accounts if a['role']=='field_operator')
    require(invitation, 'Falta la invitación autorizada para probar el calendario privado.')
    observer=build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    http(observer,RENDER,'/acceso',headers={'Origin':RENDER,'Content-Type':'application/x-www-form-urlencoded'},
         value=urlencode({'clave':invitation}).encode(),status=303,stage='Invitación privada')
    require(operator, 'Falta un código autorizado para vigilar el carril operativo.')

    def snapshot():
        return http(observer,RENDER,'/api/publico',stage='Calendario con invitación')

    credentials=None
    acta_path=None
    try:
        if observer:
            current=snapshot()
            compare(current)
            denied()
        if observer and operator:
            auth=http(observer,RENDER,'/sandbox/auth/v1/token',headers={'Origin':RENDER},
                      value={'code':operator},stage='Autenticación del operador')
            mask_strings(auth)
            credentials={'Authorization':'Bearer '+auth['access_token'],'Origin':RENDER}
            profiles=http(observer,RENDER,PROFILE,headers=credentials,stage='Perfil de la cuenta de ensayo')
            require(len(profiles)==1 and profiles[0]['user_id']==auth['user']['id'],
                    'La identidad de la cuenta de ensayo no coincide.')
            role=profiles[0]['role']
            require(role in ('field_operator','admin'),'El ensayo requiere operador de campo o administrador general.')
            assigned=http(observer,RENDER,'/sandbox/rest/v1/field_assignments',headers=credentials,
                          stage='Asignación de campos de la cuenta de ensayo')
            fields={row['pitch_id'] for row in assigned}
            scheduled={match['pitch_id'] for match in current['matches']}
            def acta(match):
                return '/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+match['id']})
            if role=='field_operator':
                require(len(assigned)==len(fields)==1 and fields<=scheduled,
                        'El operador no tiene exactamente un campo operativo.')
                own=next(m for m in current['matches'] if m['pitch_id'] in fields)
                other=next(m for m in current['matches'] if m['pitch_id'] not in fields)
                http(observer,RENDER,acta(other),headers=credentials,status=403,stage='Denegar acta de otro campo')
            else:
                require(fields==scheduled and len(fields)==9,'Administración no tiene acceso a los nueve campos.')
                own=current['matches'][0]
            acta_path=acta(own)
            evidence({'perfil_de_control':role,'aislamiento_entre_campos':role=='field_operator'})
        # Only invited readers receive the cached snapshot. Stop on the first failure
        # or on sustained degradation, and never write sports records in hosted preprod.
        levels=((1,15),(2,20),(4,60)) if observer else ((1,60),)
        for rate,seconds in levels:
            observed=[];controls=[]
            with ThreadPoolExecutor(max_workers=rate) as pool:
                for tick in range(seconds):
                    began=monotonic()
                    def read(_):
                        start=monotonic()
                        if observer:
                            value=snapshot()
                            require(value['matchCount']==145 and len(value['teams'])==53,'Inventario diferente durante la carga.')
                        else:
                            denied()
                        return (monotonic()-start)*1000
                    futures=[pool.submit(read,i) for i in range(rate)]
                    if credentials and tick%5==0:
                        started=monotonic()
                        events=http(observer,RENDER,acta_path,headers=credentials,stage='Acta propia durante la carga')
                        require(isinstance(events,list),'La lectura operativa del acta es inválida.')
                        controls.append((monotonic()-started)*1000)
                    batch=[f.result() for f in futures]
                    observed.extend(batch)
                    require(len(observed)<8 or sum(ms>2000 for ms in observed[-8:])<4,
                            'Carga interrumpida por degradación sostenida.')
                    sleep(max(0,1-(monotonic()-began)))
            evidence({'ruta':'calendario privado' if observer else 'denegacion sin invitacion',
                'solicitudes':len(observed),'duracion_minima_s':seconds,
                'p95_ms':round(sorted(observed)[(95*len(observed)+99)//100-1],1),
                'controles_operativos':len(controls),'operacion_max_ms':round(max(controls),1) if controls else None})
        if observer:
            compare(snapshot())
        denied()
    finally:
        if credentials:
            http(observer,RENDER,'/sandbox/auth/v1/logout',headers=credentials,value={},status=204,stage='Cerrar sesión')
            http(observer,RENDER,PROFILE,headers=credentials,status=401,stage='Rechazar sesión cerrada')


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        message=str(error) if isinstance(error,CheckFailed) else (
            f'Sonda HTTPS: HTTP {error.code}.' if isinstance(error,HTTPError) else 'Sonda HTTPS: '+type(error).__name__)
        print('::error::'+message.replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
        raise SystemExit(1) from None
