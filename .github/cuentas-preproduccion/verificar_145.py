"""Read-only, concurrent HTTPS certification using the eleven existing personal codes."""
import base64
import binascii
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
import sys
import tempfile
from pathlib import Path
from threading import Barrier
from urllib.parse import urlencode
from urllib.request import build_opener
from uuid import UUID

from aprovisionar import APP_FIELDS, NoRedirect, PROFILE, RENDER, ROOT, RPC, CheckFailed, http, mask, require
from certificar import close, decrypt_accounts, session


sys.path.insert(0,str(ROOT/'planificador'))
from codigo_acceso import decode, encode


def mask_strings(value):
    if isinstance(value,str):
        mask(value)
    elif isinstance(value,list):
        for entry in value:
            mask_strings(entry)
    elif isinstance(value,dict):
        for entry in value.values():
            mask_strings(entry)


def config(raw):
    invitation,separator,payload=raw.partition('\n')
    invitation=invitation.strip()
    mask(invitation)
    require(separator and invitation and payload.strip(),'Se requiere la invitación seguida de cuentas.json.')
    payload=payload.strip().removeprefix('\ufeff').lstrip()
    first,separator,rest=payload.partition('\n')
    if separator and first.strip().lower() in ('```','```json') and rest.rstrip().endswith('```'):
        payload=rest.rstrip()[:-3].strip().removeprefix('\ufeff').lstrip()
    try:
        rows=json.loads(payload)
    except json.JSONDecodeError as error:
        raise CheckFailed(f'El contenido de cuentas.json no es JSON válido (línea {error.lineno}, columna {error.colno} del JSON).') from None
    mask_strings(rows)
    require(isinstance(rows,list) and len(rows)==11,'Se requieren once cuentas en la lista JSON.')
    accounts=[]
    registered=set()
    for row in rows:
        require(isinstance(row,dict) and row.get('role') in ('admin','field_operator'),'El perfil del JSON no es válido.')
        pitch_id=row.get('pitch_id')
        if row['role']=='field_operator':
            require(isinstance(pitch_id,str),'Operador sin campo válido.')
            pitch=APP_FIELDS.get(pitch_id,pitch_id)
            require(pitch in APP_FIELDS.values(),'Campo ajeno al inventario autorizado.')
        else:
            require(pitch_id is None,'La administración general no debe tener un campo asignado.')
            pitch=None
        uid=row.get('user_id')
        try:
            if 'code' in row:
                code=row['code']
                email,password=decode(code)
                code=code.strip()
            else:
                code=encode(row['email'],row['password'])
                email,password=decode(code)
            if uid is not None:
                uid=str(UUID(uid))
                require(uid not in registered,'Identificador repetido en cuentas.json.')
                registered.add(uid)
        except (ValueError,TypeError,KeyError,AttributeError):
            raise CheckFailed('Código, identidad o credencial con formato inválido.') from None
        for secret in (code,email,password,uid):
            mask(secret)
        require(row.get('email',email)==email and row.get('password',password)==password,
                'El código no coincide con su identidad en cuentas.json.')
        accounts.append({'code':code,'email':email,'uid':uid,'role':row['role'],'pitch':pitch})
    fields=[a['pitch'] for a in accounts if a['role']=='field_operator']
    require(len({a['email'].casefold() for a in accounts})==11 and len(fields)==9 and set(fields)==set(APP_FIELDS.values()),
            'Se requieren once identidades distintas, nueve campos y dos administradores.')
    return invitation,accounts


def encrypted_config(raw,encoded):
    values=raw.splitlines()
    for value in values:
        mask(value)
    require(len(values)==2 and all(value.strip() for value in values),
            'Para el archivo GPG se necesita la invitación y la frase de cifrado en dos líneas.')
    require(len(encoded)<=49152,'El secreto del archivo cifrado supera el tamaño admitido.')
    try:
        encrypted=base64.b64decode(''.join(encoded.split()),validate=True)
    except (ValueError,binascii.Error):
        raise CheckFailed('El secreto del archivo cifrado no contiene Base64 válido.') from None
    with tempfile.TemporaryDirectory() as home:
        path=Path(home)/'cuentas.json.gpg'
        path.write_bytes(encrypted)
        plaintext=decrypt_accounts(path,values[1])
    try:
        payload=plaintext.decode('utf-8-sig')
    except UnicodeError:
        raise CheckFailed('El archivo descifrado no contiene texto UTF-8 válido.') from None
    return config(values[0]+'\n'+payload)


def verify_identity(account,actor,role,token):
    try:
        encoded=token.split('.')[1]
        claims=json.loads(base64.urlsafe_b64decode(encoded+'='*(-len(encoded)%4)))
        email=claims['email']
        if isinstance(email,str):
            mask(email)
        agrees=isinstance(email,str) and email.casefold()==account['email'].casefold() and claims.get('sub')==actor
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        agrees=False
    require(agrees and role==account['role'] and (account['uid'] is None or actor==account['uid']),
            'La sesión no coincide con la identidad del archivo.')


def compare(state):
    expected=json.loads((ROOT/'docs/certificacion/calendario-145/inventario.json').read_text())
    fields=('id','category_id','phase','group_name','kickoff_at','pitch_id','home_team_id',
            'away_team_id','home_source','away_source')

    def match(row,source=False):
        entry={key:row[key] for key in fields}
        entry['kickoff_at']=datetime.fromisoformat(entry['kickoff_at'])
        if source:
            entry['pitch_id']=APP_FIELDS[entry['pitch_id']]
        return entry

    actual={row['id']:match(row) for row in state['matches']}
    target={row['id']:match(row,True) for row in expected['partidos']}
    require(len(state['matches'])==state['matchCount']==len(actual)==len(target)==145 and actual==target,
            'El inventario HTTPS difiere fila a fila del Excel.')
    team_keys=('id','name','category_id','group_name')
    teams=lambda rows: {tuple(row[k] for k in team_keys) for row in rows}
    require(len(state['teams'])==53 and teams(state['teams'])==teams(expected['equipos']),'El inventario HTTPS de equipos difiere.')
    require(all(row['status']=='scheduled' and all(row[k] is None for k in
                ('home_score','away_score','home_penalties','away_penalties')) for row in state['matches']),
            'El calendario HTTPS contiene actividad de competición.')
    require(len(state['groups'])==11 and not any(g['complete'] for g in state['groups']),
            'Las clasificaciones iniciales no coinciden con el estado programado.')
    picks={}
    for row in state['matches']:
        picks.setdefault(row['pitch_id'],row['id'])
    require(set(picks)==set(APP_FIELDS.values()),'Los campos operativos difieren.')
    return picks


def main():
    raw=os.environ.pop('TROFEU_PREPROD_145_TEST_INPUT','')
    encrypted=os.environ.pop('TROFEU_PREPROD_145_GPG','')
    invitation,accounts=encrypted_config(raw,encrypted) if encrypted else config(raw)
    http(build_opener(NoRedirect()),RENDER,'/api/publico',status=401,stage='Acceso sin invitación')
    observer=session(invitation)
    picks=compare(http(observer,RENDER,'/api/publico',stage='Inventario HTTPS inicial'))
    barrier=Barrier(11,timeout=45)

    def verify(account):
        opener=session(invitation)
        auth=http(opener,RENDER,'/sandbox/auth/v1/token',headers={'Origin':RENDER},
                  value={'code':account['code']},stage='Autenticación real por código')
        mask_strings(auth)
        token=auth['access_token']
        actor=auth['user']['id'];mask(actor)
        headers={'Authorization':'Bearer '+token,'Origin':RENDER}
        try:
            roles=http(opener,RENDER,PROFILE,headers=headers,stage='Perfil real')
            require(len(roles)==1 and roles[0]['user_id']==actor,'Perfil inesperado.')
            role=roles[0]['role']
            # The protected profile call has already validated the bearer with the server.
            verify_identity(account,actor,role,token)
            barrier.wait()
            assigned=http(opener,RENDER,'/sandbox/rest/v1/field_assignments',headers=headers,stage='Campos asignados')
            fields={row['pitch_id'] for row in assigned}
            require(fields<=picks.keys() and len(assigned)==len(fields)==(1 if role=='field_operator' else 9),
                    'Asignaciones incorrectas.')
            if role=='field_operator':
                require(fields=={account['pitch']},'El campo real no coincide con el archivo.')
            for pitch,mid in picks.items():
                allowed=role=='admin' or pitch in fields
                management=http(opener,RENDER,RPC,headers=headers,value={'p_match_id':mid},stage='Permiso de gestión')
                require(management is allowed,'No coincide el aislamiento del campo.')
                http(opener,RENDER,'/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+mid}),
                     headers=headers,status=200 if allowed else 403,stage='Alcance del acta')
            metadata=http(opener,RENDER,'/api/planificador/meta',headers=headers,stage='Planificador privado')
            require({field['id'] for field in metadata['fields']}==fields and len(metadata['matches'])==145,
                    'El planificador muestra un inventario o ámbito inesperado.')
            http(opener,RENDER,'/api/plantillas/template',headers=headers,status=403,stage='Restringir importación a superadministración')
            http(opener,RENDER,'/api/escudos',headers=headers,value={},status=403,stage='Restringir edición de escudos')
            if role=='admin':
                control=http(opener,RENDER,'/api/planificador/competition',headers=headers,stage='Control administrativo')
                require(len(control['matches'])==145,'Dirección no recibió los 145 encuentros.')
                for team in ('u11-penya-independent','u12-penya-independent'):
                    http(opener,RENDER,'/api/equipaciones?team='+team,headers=headers,stage='Equipaciones de los equipos nuevos')
            return actor,role,fields
        finally:
            close(opener,headers)
            http(opener,RENDER,PROFILE,headers=headers,status=401,stage='Rechazar sesión cerrada')

    with ThreadPoolExecutor(max_workers=11) as pool:
        results=list(pool.map(verify,accounts))
    require(len({actor for actor,_,_ in results})==11 and sum(role=='admin' for _,role,_ in results)==2 and
            {next(iter(fields)) for _,role,fields in results if role=='field_operator'}==set(picks),
            'Las identidades o la cobertura de campo no coinciden.')
    compare(http(observer,RENDER,'/api/publico',stage='Inventario HTTPS después de las sesiones'))
    print('HTTPS: 11 sesiones simultáneas, 9 operadores, 2 administradores, 72 actas ajenas rechazadas.')
    print('145 partidos sin resultados; 53 equipos, 9 campos, 11 clasificaciones y planificador verificados.')


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        # Only fixed verifier messages and exception types enter runner annotations.
        message=str(error) if isinstance(error,CheckFailed) else 'Falló la prueba HTTPS: '+type(error).__name__
        if os.environ.get('GITHUB_ACTIONS')=='true':
            print('::error::'+message.replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
        raise SystemExit(message) from None
