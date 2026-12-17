"""Read-only HTTPS smoke test of the temporary demonstration access."""
import hashlib
import hmac
import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = 'https://trofeu-ibiza-preproduccion.onrender.com'
CONTEXT = 'trofeu-demo-readonly-2026-12-17-v1:2026-12-20T23:00:00Z'

def opener():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

def get(client, path, method='GET', body=None):
    req = urllib.request.Request(BASE + path, data=body, method=method,
        headers={'User-Agent':'Trofeu-Demo-ReadOnly-Smoke/1','Accept-Encoding':'identity',
                 'Origin':BASE,'Content-Type':'application/json'})
    try:
        with client.open(req, timeout=12) as res:
            return res.status, res.read(12*1024*1024), dict(res.headers)
    except urllib.error.HTTPError as err:
        return err.code, b'', dict(err.headers)
    except (OSError, TimeoutError):
        return 0, b'', {}

def check(condition, label):
    if not condition:
        raise SystemExit('Fallo: '+label)

def main():
    key=os.environ.get('TROFEU_GATEWAY_TEST_INVITATION','')
    check(32<=len(key)<=128,'invitación de ensayo no disponible')
    token=hmac.new(key.encode(),CONTEXT.encode(),hashlib.sha256).hexdigest()
    path='/demostracion/'+token
    deadline=time.monotonic()+240
    while True:
        client=opener()
        status,html,headers=get(client,path)
        # The handler order is not guaranteed. Verify the cookie explicitly.
        cookies=[c for h in client.handlers if isinstance(h,urllib.request.HTTPCookieProcessor) for c in h.cookiejar]
        if status==200 and b'Trofeu' in html and any(c.name=='__Host-trofeu-demo' for c in cookies):
            break
        if time.monotonic()>=deadline:
            raise SystemExit('El despliegue no ha abierto el acceso de demostración en la ventana prevista.')
        time.sleep(8)
    check(get(opener(),'/')[0]==401,'la entrada normal dejó de ser privada')
    check(get(opener(),'/api/publico')[0]==401,'el calendario se hizo anónimo')
    status,data,_=get(client,'/api/publico')
    check(status==200,'calendario no disponible')
    catalogue=json.loads(data)
    teams=catalogue['teams']
    check(catalogue['matchCount']==145 and len(catalogue['matches'])==145,'inventario de partidos incorrecto')
    check(len(teams)==53 and all(t.get('crest_url') for t in teams),'catálogo de escudos incompleto')
    check(all(not t.get('photo_url') for t in teams),'fotografías privadas')
    check(len(catalogue['categories'])==6,'categorías incorrectas')
    check(len(catalogue['pitches'])==9,'campos incorrectos')
    for team in (teams[0],teams[len(teams)//2],teams[-1]):
        crest=urllib.parse.urlsplit(team['crest_url'])
        check(not crest.scheme and not crest.netloc and crest.path=='/api/escudos','escudo no alojado')
        status,body,headers=get(client,team['crest_url'])
        check(status==200 and len(body)>20 and body[:4]==b'RIFF','escudo no disponible')
        query=urllib.parse.urlencode({'team':team['id']})
        status,body,_=get(client,'/api/equipaciones?'+query)
        check(status==200 and bool(json.loads(body).get('home_kit_url')),'equipación no disponible')
        status,body,_=get(client,'/api/plantilla-publicada?'+query)
        check(status==200 and json.loads(body)=={'players':[],'coaches':[]},'plantilla privada expuesta')
    check(get(client,'/api/contenidos')[0]==200,'contenidos no disponibles')
    check(get(client,'/lib/actualizacion-publica.mjs')[0]==200,'módulos no disponibles')
    for route in ('/api/planificador/state','/api/plantillas/template','/api/organizacion/incidencias','/sandbox/rest/v1/players','/sandbox/rest/v1/match_events'):
        check(get(client,route)[0]==403,'ruta privada accesible')
    check(get(client,'/sandbox/auth/v1/token','POST',b'{}')[0]==403,'acceso de organización disponible')
    print('HTTPS OK: 145 partidos, 53 equipos/escudos, 6 categorías, 9 campos; 3 escudos y camisetas descargados, plantillas vacías, rutas privadas rechazadas.')
    print('DEMO_URL='+BASE+path)

if __name__=='__main__':
    main()
