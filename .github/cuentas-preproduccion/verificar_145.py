"""Read-only, concurrent HTTPS certification using the eleven existing personal codes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
from threading import Barrier
from urllib.parse import urlencode
from urllib.request import build_opener

from aprovisionar import APP_FIELDS, NoRedirect, PROFILE, RENDER, ROOT, RPC, CheckFailed, http, mask, require
from certificar import close, session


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
    values=os.environ.pop('TROFEU_PREPROD_145_TEST_INPUT','').splitlines()
    for value in values:
        mask(value)
    require(len(values)==12 and all(values) and len(set(values[1:]))==11,
            'Falta el secreto de prueba: invitación y once códigos personales distintos.')
    invitation,*codes=values
    http(build_opener(NoRedirect()),RENDER,'/api/publico',status=401,stage='Acceso sin invitación')
    observer=session(invitation)
    picks=compare(http(observer,RENDER,'/api/publico',stage='Inventario HTTPS inicial'))
    barrier=Barrier(11,timeout=45)

    def verify(code):
        opener=session(invitation)
        auth=http(opener,RENDER,'/sandbox/auth/v1/token',headers={'Origin':RENDER},
                  value={'code':code},stage='Autenticación real por código')
        token=auth['access_token'];mask(token)
        actor=auth['user']['id'];mask(actor)
        headers={'Authorization':'Bearer '+token,'Origin':RENDER}
        try:
            roles=http(opener,RENDER,PROFILE,headers=headers,stage='Perfil real')
            require(len(roles)==1 and roles[0]['user_id']==actor,'Perfil inesperado.')
            role=roles[0]['role']
            require(role in ('admin','field_operator'),'Se recibió un perfil ajeno al ensayo.')
            barrier.wait()
            assigned=http(opener,RENDER,'/sandbox/rest/v1/field_assignments',headers=headers,stage='Campos asignados')
            fields={row['pitch_id'] for row in assigned}
            require(fields<=picks.keys() and len(assigned)==len(fields)==(1 if role=='field_operator' else 9),
                    'Asignaciones incorrectas.')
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
        results=list(pool.map(verify,codes))
    require(len({actor for actor,_,_ in results})==11 and sum(role=='admin' for _,role,_ in results)==2 and
            {next(iter(fields)) for _,role,fields in results if role=='field_operator'}==set(picks),
            'Las identidades o la cobertura de campo no coinciden.')
    compare(http(observer,RENDER,'/api/publico',stage='Inventario HTTPS después de las sesiones'))
    print('HTTPS: 11 sesiones simultáneas, 9 operadores, 2 administradores, 72 actas ajenas rechazadas.')
    print('145 partidos sin resultados; 53 equipos, 9 campos, 11 clasificaciones y planificador verificados.')


if __name__=='__main__':
    try:
        main()
    except CheckFailed as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit('Falló la prueba HTTPS: '+type(error).__name__) from None
