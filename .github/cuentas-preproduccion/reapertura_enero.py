"""Restore the previously authorized read-only spectator window."""
from urllib.error import HTTPError
from urllib.request import build_opener, Request

from acceso_individual_https import BASE, NoRedirect, WINDOW, credential, http, login, require

client = build_opener(NoRedirect())


def status(path, headers=None, method=None, base=BASE):
    try:
        response = client.open(Request(base+path, headers=headers or {}, method=method), timeout=15)
    except HTTPError as error:
        response = error
    with response:
        return response.status


def verify_private():
    for path in ('/api/organizacion/premios', '/api/planificador/competition', '/sandbox/rest/v1/players'):
        require(status(path) == 401, 'Ruta privada accesible: '+path)
    require(status(WINDOW, method='POST') in (401,403), 'Control de apertura accesible sin cuenta.')
    require(status('/sandbox/rest/v1/rpc/operator_match_status', method='POST') in (401,403),
            'Escritura deportiva accesible sin cuenta.')


verify_private()
print('::notice::Rutas privadas y escrituras anónimas rechazadas.', flush=True)
if status('/api/publico') != 200:
    headers, role = login(client, credential('TROFEU_PREMIOS_ADMIN_CODE'))
    require(role in ('admin','superadmin'), 'La sesión debe pertenecer a Dirección.')
    try:
        result = status(WINDOW, headers=headers, method='POST')
        print(f'::notice::Control autenticado de reapertura: HTTP {result}.', flush=True)
        require(result == 204, 'La ventana pública no admite reapertura con la configuración activa.')
    finally:
        http(client, BASE, '/sandbox/auth/v1/logout', headers=headers, value={}, status=204,
             stage='Cerrar sesión de Dirección')
require(status('/', {'Accept':'text/html'}) == 200, 'La portada sigue cerrada.')
data = http(client, BASE, '/api/publico', stage='Marcador público')
require(len(data['teams'])==53 and data['matchCount']==145 and len(data['matches'])==145
        and len(data['categories'])==6 and bool(data['groups']), 'Inventario público incompleto.')
require(not {'players','coaches','votes','matchEvents'} & data.keys()
        and all('photo_url' not in row for row in data['teams']), 'Datos reservados en el marcador.')
verify_private()
require(status('/api/publico',base='https://trofeu-ibiza-preproduccion.onrender.com')==401,
        'Dominio de Render accesible sin cuenta.')
print('::notice::Portada y datos de 145 partidos, seis categorías y sus grupos públicos por HTTPS sin credenciales ni cookies. Dominio Render privado.', flush=True)
