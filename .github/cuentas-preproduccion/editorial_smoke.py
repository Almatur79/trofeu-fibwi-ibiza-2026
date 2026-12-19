"""Check the read-only demo after the editorial change without disclosing its link."""
import concurrent.futures
import hashlib
import hmac
import json
import os
import urllib.parse
import urllib.request

from aprovisionar import mask
from demo_smoke import CONTEXT, check, get, opener
from verificar_145 import compare


def main():
    key = os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION', '')
    check(32 <= len(key) <= 128, 'invitación de ensayo no disponible')
    mask(key)
    token = hmac.new(key.encode(), CONTEXT.encode(), hashlib.sha256).hexdigest()
    mask(token)
    viewer = opener()
    status, page, _ = get(viewer, '/demostracion/' + token)
    check(status == 200 and b'sponsor-organisers' in page, 'demostración editorial no disponible')
    check(get(opener(), '/')[0] == 401, 'entrada sin invitación')
    status, data, _ = get(viewer, '/api/publico')
    check(status == 200, 'calendario no disponible')
    inventory=json.loads(data)
    compare(inventory)
    teams=inventory['teams']
    check(all(team.get('crest_url') and not team.get('photo_url') for team in teams),
          'catálogo de escudos o protección de fotografías')
    samples=(teams[0],teams[len(teams)//2],teams[-1])
    for team in samples:
        crest=urllib.parse.urlsplit(team['crest_url'])
        check(not crest.scheme and not crest.netloc and crest.path=='/api/escudos' and
              get(viewer,team['crest_url'])[1].startswith(b'RIFF'),'escudo de ensayo no disponible')
        query=urllib.parse.urlencode({'team':team['id']})
        status,body,_=get(viewer,'/api/equipaciones?'+query)
        check(status==200 and bool(json.loads(body).get('home_kit_url')),'equipación de ensayo no disponible')
    status, module, _ = get(viewer, '/lib/descubre-ibiza.mjs')
    check(status == 200 and b'Ibiza en invierno' in module, 'guía no disponible')
    for asset in ('marca', 'ultima-hora', 'afb', 'tribuna-sol', 'veloviajes', 'genova',
                  'dalt-vila', 'carrer-conquista', 'ses-salines'):
        status, body, _ = get(viewer, f'/lib/ibiza/{asset}.webp')
        check(status == 200 and body.startswith(b'RIFF'), 'recurso editorial no disponible: '+asset)
    check(get(viewer,'/lib/audiencia.mjs')[0]==200,'el módulo de audiencia no carga en demostración')
    check(b'my-trofeu-clock' in page, 'Mi Trofeu no está en la versión alojada')
    for asset in ('quiz-ui.mjs','quiz-day.mjs','Trofeu_Quiz_Challenge_2026.json'):
        status,body,_=get(viewer,'/lib/quiz/'+asset)
        check(status==200 and bool(body), 'recurso del Quiz no disponible: '+asset)
        if asset.endswith('.json'):
            quiz=json.loads(body)
            check(len(quiz['questions'])==160,'banco del Quiz incompleto')
    check(get(viewer,'/api/organizacion/premios')[0]==403,'la demostración puede leer premios')
    print('::notice::Mi Trofeu y los tres recursos del Quiz disponibles por HTTPS; premios privados.')
    check(get(viewer,'/api/organizacion/audiencia')[0]==403,'la demostración puede leer audiencia')
    check(get(opener(),'/api/organizacion/audiencia')[0]==401,'informe de audiencia anónimo')
    print('::notice::Audiencia HTTPS: el módulo carga en la demostración y el informe queda protegido.')
    check(get(viewer, '/api/plantillas/template')[0] == 403, 'la plantilla privada es accesible')
    check(get(viewer, '/sandbox/auth/v1/token', 'POST', b'{}')[0] == 403, 'demostración permite autenticación')
    print('::notice::HTTPS demostró 145 partidos, 53 equipos, nueve campos, guía y nueve imágenes. Área privada protegida.')
    sources = ('https://www.conselldeivissa.es/', 'https://www.illesbalears.travel/es',
               'https://whc.unesco.org/en/list/417/')

    def visit(url):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'TrofeuIbizaEditorial/1.0'})
            with urllib.request.urlopen(request, timeout=9) as response:
                return url, response.status, response.geturl()
        except (OSError, TimeoutError) as error:
            return url, getattr(error,'code',type(error).__name__), None

    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for result in pool.map(visit, sources):
            print('::notice::'+json.dumps(result))


if __name__ == '__main__':
    main()
