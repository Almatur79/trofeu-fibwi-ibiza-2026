"""One bounded benchmark through the external Render TLS origin. No official data."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from gzip import decompress
from http.client import HTTPSConnection
from http.cookiejar import CookieJar
import json
import os
from threading import Event, Lock, local
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

ORIGIN = 'https://trofeu-ibiza-ensayo-efimero.onrender.com'
RPC = '/sandbox/rest/v1/rpc/operator_'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def run():
    invitation = os.environ['PREPROD_INVITATION']
    password = os.environ['TROFEU_ENSAYO_AUTH_PASSWORD']
    jar = CookieJar()
    opener = build_opener(NoRedirect(), HTTPCookieProcessor(jar))
    counters = Counter()
    budget_lock = Lock()
    traffic = 0
    exhausted = Event()

    def charge(length):
        nonlocal traffic
        with budget_lock:
            traffic += length + 4096
            if length>500000 or traffic>35_000_000:
                exhausted.set()
                raise RuntimeError('Presupuesto de transferencia agotado')

    def request(path, *, value=None, token=None, expected=200, raw=None, invited=True, timeout=18):
        payload = raw if raw is not None else (json.dumps(value).encode() if value is not None else None)
        headers = {'Origin':ORIGIN, 'Accept-Encoding':'gzip'}
        if payload is not None:
            headers['Content-Type'] = 'application/json' if raw is None else 'application/x-www-form-urlencoded'
        if token:
            headers['Authorization'] = 'Bearer '+token
        req = Request(ORIGIN+path, data=payload, headers=headers)
        client = opener if invited else build_opener(NoRedirect())
        try:
            response = client.open(req, timeout=timeout)
        except HTTPError as exc:
            response = exc
        with response:
            status = response.code
            body = response.read(500001)
            charge(len(body))
            if expected is not None and status != expected:
                raise RuntimeError(f'{path.split("?")[0]}: HTTP {status}, se esperaba {expected}')
            if status == 200 and response.headers.get('Content-Encoding') == 'gzip':
                body = decompress(body)
            return status, body

    commit = os.environ['RENDER_GIT_COMMIT'].encode()
    for _ in range(25):
        try:
            status, health = request('/healthz', expected=None, invited=False)
        except (URLError, TimeoutError):
            status, health = 'transport', b''
        if status == 200 and health == commit:
            break
        sleep(3)
    else:
        raise RuntimeError('El commit de ensayo no está activo en la URL HTTPS')
    request('/api/publico', invited=False, expected=401)
    request('/acceso', raw=urlencode({'clave':invitation}).encode(), expected=303)
    cold = Counter()
    for _ in range(4):
        status, body = request('/api/publico', expected=None)
        cold[status] += 1
        if status == 200:
            break
        if status != 503:
            raise RuntimeError(f'Lectura de arranque: HTTP {status}')
        sleep(3)
    else:
        raise RuntimeError('La copia del marcador no se recuperó al arrancar')
    print(json.dumps({'preparacion_http':dict(cold),'commit':commit.decode()}),flush=True)
    before = json.loads(body)
    teams = {t['id']:t['name'] for t in before['teams']}
    matches = before['matches']
    if os.getenv('TROFEU_ENSAYO_GENERADOR')=='smoke':
        page=request('/')[1]
        assert b'const actaTimeoutMs=30000' in page
        assert b'nav-standings' in page
        assert b'a\xc3\xban no disponibles' in page
        assert len(teams)==53 and len(matches)==145
        assert sum(m['status']=='finished' for m in matches)==9
        print(json.dumps({'verificacion_final_https':True,'commit':commit.decode(),
            'invitacion_requerida':True,'partidos':len(matches),'equipos':len(teams),
            'plazo_actas_ms':30000,'bytes_contabilizados':traffic}),flush=True)
        return
    if (len(teams)!=53 or len(matches)!=145
            or not all(n.startswith('Equipo de ensayo ') for n in teams.values())):
        raise RuntimeError('El inventario no corresponde a la copia ficticia autorizada')
    eligible = [m for m in matches if m['phase']=='group' and m['status']=='scheduled'
                and m['home_score'] is None and m['away_score'] is None]
    def hosted_pitch(pitch):
        if pitch in ('canto-0','josep-0'):
            return pitch
        return pitch.removesuffix('-0').replace('-', '')

    lanes = sorted({hosted_pitch(m['pitch_id']) for m in matches})
    assert len(lanes)==9
    games = [next((m for m in eligible if hosted_pitch(m['pitch_id'])==lane),None) for lane in lanes]
    if any(game is None for game in games):
        raise RuntimeError('Faltan partidos de ensayo sin empezar en alguna instalación')
    print(json.dumps({'partidos_de_ensayo':len(games),'plazo_acta_s':30}),flush=True)
    sessions = []
    for index in range(11):
        value = {'email':f'campo-{index+1:02d}@fixture.example','password':password}
        auth = json.loads(request('/sandbox/auth/v1/token',value=value)[1])
        sessions.append(auth['access_token'])
    assert len(set(sessions))==11
    for i, game in enumerate(games):
        assigned = json.loads(request('/sandbox/rest/v1/field_assignments',token=sessions[i])[1])
        assert [x['pitch_id'] for x in assigned]==[game['pitch_id']]
        other=games[(i+1)%9]['id']
        request('/sandbox/rest/v1/match_events?match_id=eq.'+other,token=sessions[i],expected=403)
        request(RPC+'match_status',token=sessions[i],value={
            'p_match_id':game['id'],'p_status':'live','p_updated_at':game['updated_at']})

    operations = []
    for i in range(11):
        g=games[i%9]
        operations.append((sessions[i],{'p_match_id':g['id'],'p_team_id':g['home_team_id'],
            'p_event_type':'goal','p_minute':4,'p_request_id':str(uuid4())}))

    def event(operation):
        token,payload=operation
        start=monotonic()
        result=json.loads(request(RPC+'add_event',token=token,value=payload,timeout=30)[1])
        return result,round(1000*(monotonic()-start),1)

    cookie = '; '.join(item.name+'='+item.value for item in jar)
    readers_state = local()
    connections = []
    start=monotonic()
    def read(index):
        sleep(max(0,start+index/50-monotonic()))
        if exhausted.is_set():
            return 'presupuesto'
        if not hasattr(readers_state,'connection'):
            readers_state.connection=HTTPSConnection(ORIGIN.removeprefix('https://'),timeout=12)
            connections.append(readers_state.connection)
        connection=readers_state.connection
        try:
            connection.request('GET','/api/publico',headers={'Cookie':cookie,'Accept-Encoding':'gzip'})
            response=connection.getresponse()
            body=response.read(500001)
        except (OSError, EOFError):
            connection.close()
            return 'transporte'
        charge(len(body))
        if response.status==200 and index%50==0:
            assert json.loads(decompress(body) if response.getheader('Content-Encoding')=='gzip' else body)['matchCount']==145
        return response.status

    with ThreadPoolExecutor(48) as readers, ThreadPoolExecutor(11) as writers:
        load=[readers.submit(read,i) for i in range(3000)]
        sleep(3)
        failure = None
        try:
            first=list(writers.map(event,operations))
            sleep(max(0,start+30-monotonic()))
            replay=list(writers.map(event,operations))
        except (OSError, RuntimeError) as err:
            failure = err
        counters.update(f.result() for f in load)
    for connection in connections:
        connection.close()
    duration=round(monotonic()-start,2)
    print(json.dumps({'http_lecturas':dict(counters),'duracion_carga_s':duration,'bytes_contabilizados':traffic}),flush=True)
    if failure:
        if isinstance(failure,RuntimeError):
            raise failure
        raise RuntimeError('Fallo de transporte de un acta: '+type(failure).__name__)
    assert counters[200]>0 and set(counters)<={200,429}, dict(counters)
    assert [r for r,_ in first]==[r for r,_ in replay]
    persisted=0
    for i,g in enumerate(games):
        suffix='?id=eq.'+g['id']
        game=json.loads(request('/sandbox/rest/v1/matches'+suffix,token=sessions[i])[1])[0]
        request(RPC+'match_status',token=sessions[i],value={
            'p_match_id':g['id'],'p_status':'finished','p_updated_at':game['updated_at']})
        events=json.loads(request('/sandbox/rest/v1/match_events?match_id=eq.'+g['id'],token=sessions[i])[1])
        assert len(events)==(2 if i<2 else 1)
        persisted+=len(events)
    assert persisted==11
    print(json.dumps({'ensayo':'HTTPS externo Render y Supabase gestionado',
        'generador':'Render de ensayo por URL HTTPS externa','lecturas':dict(counters),
        'actas_finalizadas':9,'escrituras':11,'reenvios':11,'eventos_persistidos':persisted,
        'acta_inicial_max_ms':max(ms for _,ms in first),
        'reenvio_max_ms':max(ms for _,ms in replay),
        'acta_max_ms':max(ms for _,ms in first+replay),'bytes_contabilizados':traffic}),flush=True)


if __name__ == '__main__':
    try:
        run()
    except RuntimeError as err:
        raise SystemExit(str(err)) from None
    except Exception as err:
        raise SystemExit('Ensayo interrumpido: '+type(err).__name__) from None
