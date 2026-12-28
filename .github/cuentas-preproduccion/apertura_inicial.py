"""Activate the existing in-memory public window with an authorized director."""
import hashlib
import json
import os
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener

from aprovisionar import CheckFailed, NoRedirect, PROFILE, RENDER, http, mask, require
from verificar_145 import mask_strings

OFFICIAL = 'https://app.trofeuibiza.com'
CONTROL = '/api/organizacion/ventana-publica'


def verify_public_squads(anon, teams):
    totals = [0, 0, 0, 0]
    for team in teams:
        roster = http(anon, OFFICIAL, '/api/plantilla-publicada?'+urlencode({'team':team['id']}),
                      stage='Plantilla pública sin sesión')
        players, coaches = roster['players'], roster['coaches']
        require(all(set(player)=={'shirt_number','full_name'} for player in players)
                and all(set(coach)=={'full_name'} for coach in coaches),
                'El endpoint de plantilla expone campos fuera del alcance.')
        totals[0] += bool(players or coaches)
        totals[1] += len(players)
        totals[2] += len(coaches)
        totals[3] += sum(player['shirt_number'] is not None for player in players)
    require(totals==[37,423,99,209],'Los recuentos públicos no coinciden con la autorización registrada.')
    print('::notice::53 fichas comprobadas; 37 equipos, 423 jugadores y 99 técnicos; 209 dorsales públicos y 214 ocultos.',flush=True)


def verify_numbers():
    anon = build_opener(NoRedirect())
    expected = json.loads(Path('.github/cuentas-preproduccion/huellas-dorsales.json').read_text())
    for team in expected:
        roster = http(anon, OFFICIAL, '/api/plantilla-publicada?'+urlencode({'team':team['id']}),
                      stage='Plantilla HTTPS sin sesión')
        players, coaches = roster['players'], roster['coaches']
        require(len(players)==team['jugadores'] and len(coaches)==team['tecnicos'],
                'Recuento público distinto a Supabase.')
        require(all(set(player)=={'shirt_number','full_name'} and type(player['shirt_number']) is int
                    for player in players) and all(set(coach)=={'full_name'} for coach in coaches),
                'El endpoint no respeta los campos de publicación.')
        pairs = '|'.join(player['full_name'].encode().hex()+':'+str(player['shirt_number'])
                         for player in sorted(players,key=lambda player:player['shirt_number']))
        require(hashlib.sha256(pairs.encode()).hexdigest()==team['huella'],
                'El nombre o dorsal público difiere de Supabase.')
    for path in ('/sandbox/rest/v1/players','/api/plantillas/existing'):
        http(anon, OFFICIAL, path, status=401, stage='Conservar el acceso privado')
    print('::notice::53 fichas cotejadas con Supabase, incluidas las dos nuevas plantillas.',flush=True)


def main():
    mode = Path('.github/cuentas-preproduccion/apertura-inicial.txt').read_text().strip()
    if mode=='verificar-dorsales':
        verify_numbers()
        return
    if mode=='verificar-movil':
        return
    require(mode in ('verificar-direccion','abrir','publicar-plantillas','reabrir'), 'Modo desconocido.')
    invitation = os.getenv('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    code = os.getenv('TROFEU_PREMIOS_ADMIN_CODE','').strip()
    mask(invitation)
    mask(code)
    require(invitation and code, 'Falta la invitación o el código autorizado de Dirección.')
    opener = build_opener(NoRedirect(),HTTPCookieProcessor(CookieJar()))
    anon = build_opener(NoRedirect())
    http(opener, OFFICIAL, '/acceso', headers={'Origin':OFFICIAL,'Content-Type':'application/x-www-form-urlencoded'},
         value=urlencode({'clave':invitation}).encode(), status=303, stage='Invitación de organización')
    auth=http(opener,OFFICIAL,'/sandbox/auth/v1/token',headers={'Origin':OFFICIAL},
              value={'code':code},stage='Autenticación de Dirección')
    mask_strings(auth)
    creds={'Origin':OFFICIAL,'Authorization':'Bearer '+auth['access_token']}
    try:
        profile=http(opener,OFFICIAL,PROFILE,headers=creds,stage='Consultar rol')
        require(len(profile)==1 and profile[0]['user_id']==auth['user']['id'] and
                profile[0]['role'] in ('admin','superadmin'),'La sesión no pertenece a Dirección.')
        print('::notice::Dirección autenticada en el dominio oficial.',flush=True)
        if mode=='verificar-direccion':
            return
        http(anon, OFFICIAL, '/api/publico',status=401,stage='Calendario cerrado antes de abrir')
        for path in ('/api/organizacion/premios','/api/planificador/competition','/sandbox/rest/v1/players'):
            http(anon,OFFICIAL,path,status=401,stage='Bloqueo de rutas sensibles')
        try:
            http(opener,OFFICIAL,CONTROL,headers=creds,method='POST',status=204,stage='Abrir ventana')
            http(anon,OFFICIAL,'/',stage='Portada sin invitación')
            state=http(anon,OFFICIAL,'/api/publico',stage='Calendario sin invitación')
            require(state['matchCount']==145 and len(state['teams'])==53,'Inventario público incorrecto.')
            require(not {'players','coaches','votes','matchEvents'} & state.keys() and
                    all('photo_url' not in row for row in state['teams']),'Datos reservados en el calendario público.')
            if mode=='publicar-plantillas':
                verify_public_squads(anon, state['teams'])
            elif mode=='reabrir':
                # Reopen the already authorized spectator window after restart.
                # Roster authorization remains unchanged; do not assume historical roster counts.
                for team in state['teams']:
                    roster=http(anon,OFFICIAL,'/api/plantilla-publicada?'+urlencode({'team':team['id']}),
                                stage='Comprobar alcance público de plantillas')
                    require(all(set(player)=={'shirt_number','full_name'} for player in roster['players'])
                            and all(set(coach)=={'full_name'} for coach in roster['coaches']),
                            'El endpoint de plantilla expone campos fuera del alcance.')
            else:
                require(http(anon,OFFICIAL,'/api/plantilla-publicada?team='+state['teams'][0]['id'],
                             stage='Plantillas públicas cerradas')=={'players':[],'coaches':[]},
                        'La plantilla pública debería estar cerrada.')
            for path in ('/api/organizacion/premios','/api/planificador/competition','/sandbox/rest/v1/players'):
                http(anon,OFFICIAL,path,status=401,stage='Bloqueo privado con el público abierto')
            http(anon,RENDER,'/api/publico',status=401,stage='Conservar el dominio de preproducción privado')
            view=http(opener,OFFICIAL,'/api/planificador/competition',headers=creds,stage='Conservar acceso de Dirección')
            require(len(view['matches'])==145,'Inventario de Dirección incorrecto.')
        except Exception:
            http(opener,OFFICIAL,CONTROL,headers=creds,method='DELETE',status=204,stage='Cierre de emergencia')
            http(anon,OFFICIAL,'/api/publico',status=401,stage='Comprobar cierre')
            print('::error::Ventana cerrada tras fallar una comprobación.',flush=True)
            raise
        print('::notice::Dominio oficial público sin contraseña; inventario 145/53; organización y dominio Render privados.',flush=True)
    finally:
        http(opener,OFFICIAL,'/sandbox/auth/v1/logout',headers=creds,value={},status=204,stage='Cerrar sesión de ensayo')


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print('::error::'+(str(error) if isinstance(error,CheckFailed) else type(error).__name__),flush=True)
        raise SystemExit(1) from None
