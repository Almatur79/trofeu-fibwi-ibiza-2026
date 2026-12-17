"""Single read-only smoke check after changing the deployed private gateway."""
import json
import os
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request

from aprovisionar import PROFILE, RENDER, http, mask, require
from carga_privada import denied, health
from certificar import close, session
from verificar_145 import compare, mask_strings


def main():
    invitation = os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION', '').strip()
    code = os.environ.pop('TROFEU_GATEWAY_TEST_CODE', '').strip()
    mask(invitation)
    mask(code)
    require(invitation, 'La invitación de prueba ya no está disponible.')
    health()
    observer = session(invitation)
    with observer.open(RENDER + '/api/publico', timeout=20) as response:
        age = response.headers.get('X-Trofeu-Snapshot-Age', '')
        require(age.isdecimal() and int(age) < 60, 'No se observó la nueva pasarela de copias.')
        tag = response.headers.get('ETag')
        require(tag,'La nueva copia no devolvió un identificador de versión.')
        inventory = json.loads(response.read(512 * 1024 + 1))
        compare(inventory)
    conditional = Request(RENDER + '/api/publico', headers={'If-None-Match':tag})
    try:
        cached = observer.open(conditional, timeout=20)
    except HTTPError as error:
        cached = error
    with cached:
        require(cached.status==304 and cached.read(1)==b'', 'La copia sin cambios no devolvió 304 sin cuerpo.')
    if code:
        auth = http(observer,RENDER,'/sandbox/auth/v1/token',headers={'Origin':RENDER},
                    value={'code':code},stage='Autenticación HTTPS de operador')
        mask_strings(auth)
        credentials = {'Authorization':'Bearer '+auth['access_token'],'Origin':RENDER}
        try:
            roles = http(observer,RENDER,PROFILE,headers=credentials,stage='Perfil del operador')
            require(len(roles)==1 and roles[0]['role']=='field_operator' and
                    roles[0]['user_id']==auth['user']['id'],'Se esperaba la cuenta de campo autorizada.')
            fields = http(observer,RENDER,'/sandbox/rest/v1/field_assignments',headers=credentials,stage='Campo asignado')
            require(len(fields)==1,'Asignación inesperada.')
            mine=next(m for m in inventory['matches'] if m['pitch_id']==fields[0]['pitch_id'])
            other=next(m for m in inventory['matches'] if m['pitch_id']!=fields[0]['pitch_id'])
            acta=lambda match: '/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+match['id']})
            require(http(observer,RENDER,acta(mine),headers=credentials,stage='Lectura de acta del propio campo')==[],
                    'Se esperaba un acta operativa sin actividad.')
            http(observer,RENDER,acta(other),headers=credentials,status=403,stage='Acta de campo ajeno denegada')
        finally:
            close(observer,credentials)
        print('::notice::Supabase mediante Render: cuenta de campo autenticada, acta propia vacía y acta ajena denegada.')
    else:
        print('::notice::No estaba disponible el código temporal; se verificó el inventario con invitación.')
    denied()
    print('::notice::Nueva pasarela HTTPS: copia vigente, HTTP 304 sin cuerpo, cotejo de 145 partidos y 53 equipos, sin invitación HTTP 401.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('::error::Comprobación de Render fallida (' + type(error).__name__ + ').')
        raise SystemExit(1) from None
