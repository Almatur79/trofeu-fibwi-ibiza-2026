"""Nine operators and two administrators using a disposable loopback PostgreSQL fixture."""
import argparse
import os
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
import json
import re
from pathlib import Path
import secrets
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg
from psycopg import sql

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
import alojado
from modelo import BASE, F11, MATCHES, field_label
from servidor import ApiError, App, Handler, PostgresSession

LOCAL_PREFIX='127.0.0.1:55432/'
RPC='/sandbox/rest/v1/rpc/'


def run(database,verify_panel=False,official_inventory=None):
    if not re.fullmatch(r'trofeu_cert_nueve_campos(?:_[a-z0-9_]+)?',database):
        raise ValueError('Usa una base desechable local de certificación.')
    local=LOCAL_PREFIX+database
    database_delay=float(os.environ.get('TROFEU_CERT_RTT_SQL_MS','0'))/1000
    audience_trial=os.environ.get('TROFEU_CERT_AUDIENCIA_SOSTENIDA')=='1'
    if audience_trial:
        assert os.environ.get('TROFEU_CERT_CARGA_SOSTENIDA')=='1' and os.environ.get('TROFEU_CERT_APERTURA_CARGA')=='1'
        assert os.environ.get('TROFEU_AUDIENCIA_AGREGADA')=='on'
    original_execute=PostgresSession.execute

    def execute_with_delay(session,query,params=()):
        count=2 if query=='begin immediate' else 1
        time.sleep(database_delay*count)
        return original_execute(session,query,params)

    if database_delay:
        PostgresSession.execute=execute_with_delay
    lanes=[(site,pitch) for site in ('putxet','rafel','josep','canto') for pitch in (1,2)]+[('antoni',0)]
    games=[]; selected=set()
    accounts={}
    tokens={}
    admins=[]
    test_password=secrets.token_urlsafe(27)
    login='trofeu_campos_'+secrets.token_hex(5)
    password=secrets.token_urlsafe(27)
    with psycopg.connect('postgresql://postgres@'+local) as db:
        assert db.execute('select count(*) from public.matches').fetchone()[0]==146
        assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()[0]==0
        db.execute(sql.SQL('create role {} login password {}').format(sql.Identifier(login),sql.Literal(password)))
        db.execute(sql.SQL('grant trofeu_worker to {}').format(sql.Identifier(login)))
        if audience_trial:
            # This database is restricted to the disposable loopback prefix above.
            db.execute('create schema trofeu_audience')
            db.execute('grant usage on schema trofeu_audience to trofeu_preprod')
            ddl=(Path(__file__).resolve().parents[1]/'docs/certificacion/AUDIENCIA-AGREGADA-DDL-BORRADOR.sql').read_text()
            db.execute(ddl.replace('BEGIN;','').replace('COMMIT;',''))
            db.execute(sql.SQL('grant trofeu_preprod to {}').format(sql.Identifier(login)))
        if official_inventory:
            db.execute("insert into public.pitches(id,venue_id,name,formats) values "
                       "('kiko1','kiko','Kiko Serra 1','{7,8}'),('kiko2','kiko','Kiko Serra 2','{7,8}')")
            db.execute('delete from public.matches')
            db.execute('delete from public.teams')
            for table,rows in [('teams',official_inventory['equipos']),('matches',official_inventory['partidos'])]:
                for row in rows:
                    query=sql.SQL('insert into public.{} ({}) values ({})').format(sql.Identifier(table),
                        sql.SQL(',').join(map(sql.Identifier,row)),sql.SQL(',').join(sql.Placeholder() for _ in row))
                    db.execute(query,list(row.values()))
            lanes=[('canto',0),('putxet',1),('putxet',2),('kiko',1),('kiko',2),('antoni',0),
                   ('josep',0),('rafel',1),('rafel',2)]
        inventory=({row['id']:{**row,'pitch_id':alojado.PITCHES[row['pitch_id']]}
                    for row in official_inventory['partidos']} if official_inventory else MATCHES)
        for venue,pitch in lanes:
            match=next(row for row in inventory.values() if row['phase']=='group'
                and (row['pitch_id']==f'{venue}-{pitch}' if official_inventory else (row['category_id'] in F11)==(pitch==0))
                and not (selected & {row['home_team_id'],row['away_team_id']}))
            selected.update((match['home_team_id'],match['away_team_id']))
            field=alojado.hosted_pitch(f'{venue}-{pitch}')
            actor=str(uuid4())
            accounts[actor+'@ensayo.test']=actor
            db.execute('insert into auth.users(id) values (%s)',(actor,))
            db.execute("insert into public.user_roles(user_id,role) values (%s,'field_operator')",(actor,))
            db.execute('insert into public.field_assignments(user_id,pitch_id) values (%s,%s)',(actor,field))
            if not official_inventory:
                db.execute("""update public.matches set kickoff_at='2026-12-28T10:00:00+01:00',
                          pitch_id=%s,venue=%s where id=%s""",(field,field_label(venue,pitch),match['id']))
            games.append((actor,match['id'],match['home_team_id']))
        for _ in range(2):
            actor=str(uuid4())
            admins.append(actor)
            accounts[actor+'@ensayo.test']=actor
            db.execute('insert into auth.users(id) values (%s)',(actor,))
            db.execute("insert into public.user_roles(user_id,role) values (%s,'admin')",(actor,))
        scorer=None
        if os.environ.get('TROFEU_CERT_SESIONES')=='1':
            team=games[0][2]
            scorer={'id':team+'-cert-dorsal', 'team_id':team, 'full_name':'Goleador ficticio', 'shirt_number':9}
            db.execute("insert into public.players(team_id,full_name,shirt_number) values (%s,%s,%s)",
                       (team,scorer['full_name'],scorer['shirt_number']))
            scorer['public_id']=str(db.execute("select id from public.players where team_id=%s and shirt_number=9",(team,)).fetchone()[0])
            db.execute("insert into trofeu_private.players values (%s,%s,%s)",(scorer['id'],team,json.dumps(scorer)))
        db.execute('update trofeu_private.workspace set published=%s where id=1',(json.dumps(BASE['partidos']),))

    opening=os.environ.get('TROFEU_CERT_APERTURA_CARGA')=='1'
    if opening:
        from preproduccion.render.servicio import COOKIE, PrivateHandler, signature
        host='fixture.onrender.com'
        https_origin='https://'+host
        invitation='synthetic-invitation-never-use-on-render'
    class LocalAuth(PrivateHandler if opening else Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path.startswith('/token') and body and body.get('password')==test_password:
                actor=accounts.get(body.get('email'))
                if actor:
                    token=secrets.token_urlsafe(32)
                    tokens[token]=actor
                    return {'access_token':token,'token_type':'bearer','expires_in':900,'user':{'id':actor}}
            if path=='/user' and token in tokens:
                return {'id':tokens[token]}
            raise ApiError(401,'Sesión de ensayo no válida.')

        def log_message(self,*args):
            pass

    dsn=f'postgresql://{login}:{password}@{local}'
    with App(('127.0.0.1',0),dsn,None,auth_url='http://127.0.0.1:1',integrated=True) as server:
        server.RequestHandlerClass=LocalAuth
        if audience_trial:
            assert server.audience_enabled
        if opening:
            server.invitation=invitation.encode()
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        backend_origin=f'http://127.0.0.1:{server.server_port}'
        origin=backend_origin
        sustained=os.environ.get('TROFEU_CERT_CARGA_SOSTENIDA')=='1'
        arrival_window=int(os.environ.get('TROFEU_CERT_VENTANA_LLEGADA','1'))
        steps=(100,250,500,1000,1500,2000,3000) if os.environ.get('TROFEU_CERT_ESCALONES')=='1' else ()
        viewer_steps=(500,1000,1500) if os.environ.get('TROFEU_CERT_SESIONES')=='1' else ()

        class UnexpectedStatus(AssertionError):
            def __init__(self,path,actual,expected,raw):
                super().__init__(path,actual,expected,raw[:200])
                self.actual=actual

        def call(path,actor=None,body=None,expect=200):
            headers={'Authorization':'Bearer '+actor} if actor else {}
            if opening:
                issued=str(int(time.time()))
                headers.update(Host=host,Origin=https_origin,Cookie=f'{COOKIE}={issued}.{signature(invitation.encode(),issued)}')
            if body is not None:
                headers['Content-Type']='application/json'
            request=Request((backend_origin if sustained and path=='/api/publico' else origin)+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            try:
                reply=urlopen(request,timeout=20)
            except HTTPError as exc:
                reply=exc
            with reply:
                raw=reply.read()
                if reply.status!=expect:
                    raise UnexpectedStatus(path,reply.status,expect,raw)
                return json.loads(raw) if raw else None

        gateway=None
        reader_port=server.server_port
        if official_inventory and os.environ.get('TROFEU_CERT_PASARELA'):
            with socket.socket() as listener:
                listener.bind(('127.0.0.1',0))
                reader_port=listener.getsockname()[1]
            gateway_options=['-limit-snapshot-reads'] if sustained else ['-public-only']
            if opening:
                assert sustained
                gateway_options=['-render-private-host',host,'-render-public-view','-render-public-until',
                    time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+600))]
            gateway=subprocess.Popen([os.environ['TROFEU_CERT_PASARELA'],'-listen',f'127.0.0.1:{reader_port}',
                                      '-backend',f'127.0.0.1:{server.server_port}',*gateway_options],
                                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                     env={**os.environ,'PREPROD_INVITATION':invitation} if opening else None)

        def sign_in(actor):
            session=call('/sandbox/auth/v1/token',body={'email':actor+'@ensayo.test','password':test_password})
            assert session['user']['id']==actor
            return session['access_token']

        def match_revision(mid,token):
            return call('/sandbox/rest/v1/matches?id=eq.'+mid,token)[0]['updated_at']

        def status(mid,value,token,revision,expected=200):
            return call(RPC+'operator_match_status',token,{
                'p_match_id':mid,'p_status':value,'p_updated_at':revision},expected)

        def event(body,token,expected=200):
            return call(RPC+'operator_add_event',token,body,expected)

        def event_body(mid,team,kind,key):
            return {'p_match_id':mid,'p_team_id':team,'p_event_type':kind,
                    'p_minute':4,'p_request_id':key}

        def supervise(token):
            return {r['id']:r for r in call('/api/planificador/competition',token)['matches']}

        try:
            if sustained:
                assert gateway
                origin=f'http://127.0.0.1:{reader_port}'
                server.preview_origin=https_origin if opening else origin
                for _ in range(50):
                    try:
                        with socket.create_connection(('127.0.0.1',reader_port),timeout=.2):
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise AssertionError('La pasarela no abrió el puerto de ensayo.')
            operators=[actor for actor,_,_ in games]
            all_actors=operators+admins
            sessions={actor:sign_in(actor) for actor in all_actors}
            assert len(set(sessions.values()))==11
            if opening:
                call('/api/organizacion/ventana-publica',sessions[admins[0]],{},204)
            began=time.monotonic()
            revisions={mid:match_revision(mid,sessions[actor]) for actor,mid,_ in games}
            foreign=[(actor,mid) for actor in operators for owner,mid,_ in games if actor!=owner]

            with ThreadPoolExecutor(18) as pool:
                def assert_isolation(pair):
                    actor,mid=pair
                    status(mid,'live',sessions[actor],revisions[mid],403)
                    call('/sandbox/rest/v1/match_events?match_id=eq.'+mid,sessions[actor],expect=403)

                if sustained:
                    # Check all denials before load without front-loading database contention.
                    with ThreadPoolExecutor(3) as preflight:
                        list(preflight.map(assert_isolation,foreign))
                else:
                    list(pool.map(assert_isolation,foreign))
                for (actor,_,_),(site,pitch) in zip(games,lanes):
                    assert call('/sandbox/rest/v1/field_assignments',sessions[actor])==[
                        {'user_id':actor,'pitch_id':f'{site}-{pitch}'}]
                for admin in admins:
                    assert revisions.keys()<=supervise(sessions[admin]).keys()
                    for _,mid,_ in games:
                        assert call(RPC+'can_manage_match',sessions[admin],{'p_match_id':mid}) is True
                list(pool.map(lambda game:status(game[1],'live',sessions[game[0]],revisions[game[1]]),games))
                assert sum(r['status']=='live' for r in call('/api/publico')['matches'])==9

                requests={actor:event_body(mid,team,'goal','goal-'+mid) for actor,mid,team in games}
                for admin,(_,mid,team) in zip(admins,games):
                    requests[admin]=event_body(mid,team,'goal','admin-'+admin)
                if scorer:
                    requests[operators[0]]['p_player_id']=scorer['id']
                    players=call('/sandbox/rest/v1/players?team_id=eq.'+scorer['team_id'],sessions[operators[0]])
                    assert players==[{'id':scorer['id'],'team_id':scorer['team_id'],'shirt_number':9,'full_name':'Dorsal 9'}]
                barrier=threading.Barrier(11)

                def simultaneous_goal(actor):
                    barrier.wait(timeout=10)
                    return event(requests[actor],sessions[actor])

                if official_inventory:
                    import asyncio
                    import resource
                    from fiabilidad.carga import burst

                    before=call('/api/publico')
                    schedule={m['id']:(m['kickoff_at'],m['pitch_id']) for m in before['matches']}
                    assert len(schedule)==145
                    validated={}
                    def validate(payload,digest):
                        if digest not in validated:
                            snapshot=json.loads(payload)
                            validated[digest]=(len(snapshot['teams'])==53 and len(snapshot['groups'])==11 and
                                {m['id']:(m['kickoff_at'],m['pitch_id']) for m in snapshot['matches']}==schedule)
                        return validated[digest]
                    conditional=os.environ.get('TROFEU_CERT_CONDICIONAL')=='1'
                    def reader_wave(count):
                        tag=None
                        if conditional:
                            headers={'Host':host} if opening else {}
                            req=Request(f'http://127.0.0.1:{reader_port}/api/publico',headers=headers)
                            with urlopen(req,timeout=10) as response:
                                tag=response.headers['ETag']
                                assert tag
                        return asyncio.run(burst(count,reader_port,None,validate,
                            spread=arrival_window if sustained and count>1 else 0,
                            host=host if opening else None,etag=tag))
                    def timed_event(actor):
                        began=time.monotonic()
                        try:
                            row=event(requests[actor],sessions[actor])
                            code=200
                        except UnexpectedStatus as error:
                            row=None
                            code=error.actual
                        except OSError:
                            row=None
                            code='transporte'
                        return row,round((time.monotonic()-began)*1000,1),code
                    call(RPC+'operator_add_event',body=requests[operators[0]],expect=401)
                    from collections import Counter

                    baseline=None
                    if viewer_steps:
                        import hashlib
                        from sesiones_espectadores import viewers
                        cold_percent=int(os.environ.get('TROFEU_CERT_FRIO_PCT','20'))
                        for number in viewer_steps:
                            # Separate new goals from stale copies left by the preceding wave.
                            for attempt in range(10):
                                req=Request(f'http://127.0.0.1:{reader_port}/api/publico',headers={'Host':host})
                                with urlopen(req,timeout=10) as response:
                                    current=json.load(response)
                                if all(not item['home_score'] and not item['away_score'] for item in current['matches']):
                                    break
                                time.sleep(1)
                            else:
                                raise AssertionError('La caché aún muestra goles de la tanda anterior.')
                            original={actor:{**requests[actor],'p_request_id':'visit-'+str(number)+'-'+str(i)}
                                      for i,actor in enumerate(all_actors)}
                            requests.update(original)
                            started=time.monotonic()
                            with ThreadPoolExecutor(1) as readers:
                                load=readers.submit(lambda: asyncio.run(viewers(number,reader_port,host,
                                    lambda body:validate(body,hashlib.sha256(body).digest()),
                                    cold_percent=cold_percent)))
                                time.sleep(2)
                                first=list(pool.map(timed_event,all_actors))
                                replay=list(pool.map(timed_event,all_actors))
                                wave=load.result()
                            times=sorted(ms for _,ms,_ in first+replay)
                            print(json.dumps({**wave,'rtt_sql_inyectada_ms':database_delay*1000,
                                'actas':dict(Counter(str(status) for _,_,status in first)),
                                'reenvios':dict(Counter(str(status) for _,_,status in replay)),
                                'acta_p95_ms':times[20],'acta_max_ms':times[-1],
                                'segundos':round(time.monotonic()-started,2)}),flush=True)
                            assert all(code==200 and row is not None for row,_,code in first+replay)
                            assert [row for row,_,_ in first]==[row for row,_,_ in replay]
                            assert first[0][0]['player_id']==scorer['id']
                            with psycopg.connect('postgresql://postgres@'+local) as verify:
                                stored=verify.execute('select count(*) from public.match_events where player_id=%s and cancelled_at is null',
                                                      (scorer['public_id'],)).fetchone()[0]
                                assert stored==1
                            print(json.dumps({'goleador_atribuido_y_reenvio_sin_duplicar':True,
                                              'sesiones':number}),flush=True)
                            assert wave['sesiones_solapadas']==number and not wave['fallos'],wave
                            assert all(key.rsplit(':',1)[1] in ('200','304','429')
                                or (cold_percent==100 and key=='navegación:503') for key in wave['estados']),wave
                            assert wave['goles_observados']==11,wave
                            if number!=viewer_steps[-1]:
                                for actor,(row,_,_) in zip(all_actors,first):
                                    call(RPC+'cancel_match_event',sessions[actor],{'p_event_id':row['id']})
                        baseline=[row for row,_,_ in first]
                    elif sustained and steps:
                        import math
                        for size in steps:
                            original={actor:{**requests[actor],'p_request_id':'step-'+str(size)+'-'+str(index)}
                                      for index,actor in enumerate(all_actors)}
                            requests.update(original)
                            started=time.monotonic()
                            cpu_start=time.process_time()
                            connections=[]
                            gateway_rss=[]
                            monitor_stop=threading.Event()
                            def observe():
                                with psycopg.connect('postgresql://postgres@'+local,autocommit=True) as monitor:
                                    while not monitor_stop.is_set():
                                        connections.append(monitor.execute("select count(*) from pg_stat_activity where datname=current_database() and pid<>pg_backend_pid()").fetchone()[0])
                                        status_file=Path('/proc',str(gateway.pid),'status')
                                        rss=next((line for line in status_file.read_text().splitlines() if line.startswith('VmRSS:')),None)
                                        if rss:
                                            gateway_rss.append(int(rss.split()[1]))
                                        monitor_stop.wait(.05)
                            with ThreadPoolExecutor(2) as readers:
                                sampler=readers.submit(observe)
                                try:
                                    load=readers.submit(reader_wave,size)
                                    time.sleep(1)
                                    first=list(pool.map(timed_event,all_actors))
                                    replay=list(pool.map(timed_event,all_actors))
                                    wave=load.result()
                                finally:
                                    monitor_stop.set()
                                    sampler.result()
                            assert all(code==200 and row is not None for row,_,code in first+replay)
                            assert [row for row,_,_ in first]==[row for row,_,_ in replay]
                            assert wave['resultados'].keys()<={'200','304','429'},wave
                            timings=sorted(ms for _,ms,_ in first+replay)
                            quantile=lambda q:timings[math.ceil(q*len(timings))-1]
                            print(json.dumps({**wave,'escenario':'una petición por sesión en la ventana',
                                              'condicional':conditional,'llegadas_s':arrival_window,'actas_200':len(first),
                                              'reenvios_200':len(replay),'acta_p50_ms':quantile(.5),
                                              'acta_p95_ms':quantile(.95),'acta_p99_ms':quantile(.99),
                                              'cpu_python_mas_generador_s':round(time.process_time()-cpu_start,3),
                                              'rss_python_acumulado_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                              'rss_pasarela_pico_muestreado_kib':max(gateway_rss,default=None),
                                              'conexiones_bd_muestreo':max(connections,default=None),
                                              'tiempo_s':round(time.monotonic()-started,2)}),flush=True)
                            # Cancel these fictitious events before the next stage to preserve
                            # the original per-match expectations for the end-to-end checks.
                            if size!=steps[-1]:
                                for actor,(row,_,_) in zip(all_actors,first):
                                    call(RPC+'cancel_match_event',
                                         sessions[actor],{'p_event_id':row['id']})
                        baseline=[row for row,_,_ in first]
                    elif sustained:
                        wave_size=1500 if opening else 500
                        assert reader_wave(1)['resultados']=={'200':1}, 'La pasarela no pudo cargar la copia inicial.'
                        ready=threading.Event()
                        waves=[]
                        def sustained_readers():
                            deadline=time.monotonic()+60
                            ready.set()
                            while time.monotonic()<deadline:
                                began=time.monotonic()
                                waves.append(reader_wave(wave_size))
                                time.sleep(max(0, .5-(time.monotonic()-began)))
                        def audience_readers():
                            # Simultaneous opt-in stress fixture: 20 attempted page views/s,
                            # above the gateway's admission budget. No visitor IDs or cookies.
                            result=Counter();started=time.monotonic()
                            for n in range(1200):
                                time.sleep(max(0,started+n/20-time.monotonic()))
                                req=Request(f'http://127.0.0.1:{reader_port}/api/audiencia/visita',
                                    data=json.dumps({'page':('home','matches','standings')[n%3],'device':'mobile'}).encode(),
                                    headers={'Host':host,'Origin':https_origin,'Content-Type':'application/json'})
                                try:response=urlopen(req,timeout=4)
                                except HTTPError as exc:response=exc
                                except OSError:
                                    result['transporte']+=1;continue
                                with response:
                                    response.read();result[str(response.status)]+=1
                            return result
                        with ThreadPoolExecutor(2 if audience_trial else 1) as readers:
                            load=readers.submit(sustained_readers)
                            audience_load=readers.submit(audience_readers) if audience_trial else None
                            assert ready.wait(5)
                            time.sleep(.025)
                            first=list(pool.map(timed_event,all_actors))
                            time.sleep(20)
                            # Assume the first responses were lost by the clients.
                            replay=list(pool.map(timed_event,all_actors))
                            load.result()
                            audience_codes=audience_load.result() if audience_load else None
                        if audience_trial:
                            from datetime import datetime,timedelta,timezone
                            from urllib.parse import urlencode
                            assert server.audience.flush(), 'No se pudo confirmar un lote final de audiencia'
                            start=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
                            report=call('/api/organizacion/audiencia?'+urlencode({'start':start.isoformat(),'end':(start+timedelta(days=1)).isoformat(),'channel':'public'}),sessions[admins[0]])
                            call('/api/organizacion/audiencia?'+urlencode({'start':start.isoformat(),'end':(start+timedelta(days=1)).isoformat()}),sessions[operators[0]],expect=403)
                            assert sum(audience_codes.values())==1200 and set(audience_codes)<={'204','429','503'},audience_codes
                            assert 0<report['visits']<=audience_codes['204'],report
                            assert all(sum(report[key].values())==report['visits'] for key in ('days','hours','pages','devices')),report
                            assert report['unique'] is None and report['geography'] is None,report
                            print(json.dumps({'audiencia_intentos':1200,'audiencia_http':dict(audience_codes),'audiencia_visitas_agregadas_confirmadas':report['visits'],'capacidad_mejor_esfuerzo':True,'marginales_consistentes':True}),flush=True)
                        baseline=[event(requests[actor],sessions[actor]) for actor in all_actors]
                        assert all(row==want and code==200
                                   for operations in (first,replay)
                                   for (row,_,code),want in zip(operations,baseline))
                        codes=Counter()
                        for wave in waves:
                            codes.update(wave['resultados'])
                        print(json.dumps({'duracion_minima_s':60,'lecturas':wave_size*len(waves),
                                          'lectores_por_tanda':wave_size,'ventana_llegada_s':arrival_window,'http_lecturas':dict(codes),'escrituras_iniciales':len(first),
                                          'reenvios_idempotentes_durante_carga':len(replay),
                                          'verificaciones_posteriores':len(baseline),
                                          'acta_max_ms':max(ms for _,ms,_ in first+replay)}),flush=True)
                        assert waves and codes['200']>0, codes
                        assert sum(codes.values())==codes['200']+codes['429'], codes
                        assert max(ms for _,ms,_ in first+replay)<15000
                    else:
                        with ThreadPoolExecutor(1) as readers:
                            for count in (100,500,1000,2000):
                                cpu=time.process_time()
                                wave=readers.submit(reader_wave,count)
                                time.sleep(.025)
                                operations=list(pool.map(timed_event,all_actors))
                                load=wave.result()
                                confirmed=[event(requests[actor],sessions[actor]) for actor in all_actors]
                                if baseline is None:
                                    baseline=confirmed
                                assert confirmed==baseline
                                assert all(row is None or row==want for (row,_,_),want in zip(operations,baseline))
                                writes=Counter(str(code) for _,_,code in operations)
                                print(json.dumps({**load,'ruta':'pasarela local' if gateway else 'backend directo',
                                                  'actas':dict(writes),'acta_max_ms':max(ms for _,ms,_ in operations),
                                                  'cpu_python_s':round(time.process_time()-cpu,3),
                                                  'rss_python_max_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),flush=True)
                                if count==1000 and (load['resultados']!={'200':1000} or writes!={'200':11}):
                                    break
                    submitted=dict(zip(all_actors,baseline))
                else:
                    submitted=dict(zip(all_actors,pool.map(simultaneous_goal,all_actors)))
                assert all(item['actor']==actor for actor,item in submitted.items())
                tokens.clear()
                list(pool.map(lambda actor:event(requests[actor],sessions[actor],401),all_actors))
                new_sessions=dict(zip(all_actors,pool.map(sign_in,all_actors)))
                assert not set(sessions.values()) & set(new_sessions.values())
                replayed=dict(zip(all_actors,pool.map(lambda actor:event(requests[actor],new_sessions[actor]),all_actors)))
                assert replayed==submitted
                sessions=new_sessions

                def card(game):
                    actor,mid,team=game
                    return event(event_body(mid,team,'yellow_card','card-'+mid),sessions[actor])

                cards=list(pool.map(card,games+games))
                assert cards[:9]==cards[9:]

                mid=games[0][1]
                revision=match_revision(mid,sessions[admins[0]])
                # Both administrators submit from the same acta revision at the same time.
                race=threading.Barrier(2)
                def halftime(admin):
                    race.wait(timeout=10)
                    try:
                        status(mid,'halftime',sessions[admin],revision)
                    except UnexpectedStatus as exc:
                        assert exc.actual==409
                        return admin,409
                    return admin,200
                decisions=dict(pool.map(halftime,admins))
                assert sorted(decisions.values())==[200,409]
                winner=next(admin for admin,code in decisions.items() if code==200)
                snapshot=supervise(sessions[admins[1]])
                assert snapshot[mid]['status']=='halftime'
                status(mid,'live',sessions[admins[1]],snapshot[mid]['updated_at'])

                def finish(game):
                    actor,mid,_=game
                    token=sessions[actor]
                    return status(mid,'finished',token,match_revision(mid,token))
                list(pool.map(finish,games))

            finished=[r for r in call('/api/publico')['matches'] if r['status']=='finished']
            assert len(finished)==9
            extra_goals={game[1] for game in games[:2]}
            assert all(r['home_score']==1+(r['id'] in extra_goals) and
                       r['away_score']==0 and r['home_fair_play']==1 for r in finished)

            with psycopg.connect(dsn) as db:
                persisted=db.execute('select match_id,event_type,created_by::text from public.match_events where cancelled_at is null').fetchall()
                expected={(mid,'goal',actor) for actor,mid,_ in games}
                expected.update((mid,'goal',admin) for admin,(_,mid,_) in zip(admins,games))
                expected.update((mid,'yellow_card',actor) for actor,mid,_ in games)
                assert len(persisted)==len(expected)==20 and set(persisted)==expected
                audit=db.execute('select actor,action,count(*) from trofeu_private.history group by actor,action').fetchall()
                audited={(actor,action):count for actor,action,count in audit}
                extra=max(0,len(viewer_steps or steps)-1)
                for actor,match,_ in games:
                    assert audited[actor,'Acta · '+match]==2+extra
                    if extra:
                        assert audited[actor,'Anular acta · '+match]==extra
                    assert audited[actor,'Marcador · '+match]==2
                for admin,(_,match,_) in zip(admins,games):
                    assert audited[admin,'Acta · '+match]==1+extra
                    if extra:
                        assert audited[admin,'Anular acta · '+match]==extra
                assert audited[winner,'Marcador · '+mid]==1+(winner==admins[1])
                assert sum(n for (_,action),n in audited.items() if action.startswith('Marcador · '))==20
            print(json.dumps({'campos':9,'operadores':9,'administradores':2,'cuentas':11,
                              'rechazos_escritura_campo_ajeno':len(foreign),'rechazos_lectura_acta_ajena':len(foreign),
                              'accesos_admin_a_campo':18,
                              'solicitudes_concurrentes_iniciales':11,'sesiones_caducadas_401':11,
                              'reenvios_tras_reautenticacion':11,'goles_persistidos':11,'tarjetas_persistidas':9,
                              'actas_cerradas':9,'conflictos_revision_admin_409':1,
                              'autoria_y_auditoria_verificadas':True,'segundos':round(time.monotonic()-began,2)}))
            if verify_panel:
                import base64
                from io import BytesIO

                from PIL import Image

                admin_token=sessions[admins[0]]
                field_token=sessions[operators[0]]
                superintendent=str(uuid4())
                with psycopg.connect('postgresql://postgres@'+local) as db:
                    db.execute('insert into auth.users(id) values (%s)',(superintendent,))
                    db.execute("insert into public.user_roles(user_id,role) values (%s,'superadmin')",(superintendent,))
                accounts[superintendent+'@ensayo.test']=superintendent
                super_token=sign_in(superintendent)
                assignment_path='/sandbox/rest/v1/field_assignments'
                assert len(call(assignment_path,admin_token))==len(call(assignment_path,super_token))==9
                assert len(call(assignment_path,field_token))==1
                fixtures=lambda: [(r['id'],r['kickoff_at'],r['pitch_id']) for r in call('/api/publico')['matches']]
                schedule_before=fixtures()
                incident_path='/api/organizacion/incidencias'
                proposal={'pitch':'putxet-1','start':600,'end':660,'description':'Ensayo aislado de incidencias'}
                call(incident_path,field_token,{**proposal,'pitch':'putxet-2'},403)
                call(incident_path,admin_token,{**proposal,'end':599},422)
                with ThreadPoolExecutor(2) as pool:
                    registered,replayed_incident=pool.map(lambda _:call(incident_path,admin_token,proposal),range(2))
                assert registered==replayed_incident
                assert [row['id'] for row in call(incident_path,super_token)]==[registered['id']]

                def kit(color):
                    image=BytesIO()
                    Image.new('RGB',(90,140),color).save(image,format='PNG')
                    return 'data:image/png;base64,'+base64.b64encode(image.getvalue()).decode()

                team=games[0][2]
                kit_path='/api/equipaciones'
                kit_url=kit_path+'?team='+team
                before=call(kit_url,admin_token)
                initial={'team':team,'revision':before['revision'],'home_kit_url':kit('yellow'),'away_kit_url':kit('blue')}
                call(kit_path,field_token,initial,403)
                first=call(kit_path,admin_token,initial)
                assert call(kit_url,admin_token)==first and first['home_kit_url']!=first['away_kit_url']
                updated={**initial,'home_kit_url':initial['away_kit_url'],'away_kit_url':initial['home_kit_url'],'revision':first['revision']}
                second=call(kit_path,super_token,updated)
                assert second['home_kit_url']==first['away_kit_url'] and second['away_kit_url']==first['home_kit_url']
                call(kit_path,admin_token,updated,409)
                primary_only={'team':team,'revision':second['revision'],'home_kit_url':None}
                single=call(kit_path,admin_token,primary_only)
                assert single['home_kit_url'] is None and single['away_kit_url']==second['away_kit_url']
                assert call(kit_url,admin_token)==single
                removed=call(kit_path,admin_token,{**initial,'revision':single['revision'],'home_kit_url':None,'away_kit_url':None})
                assert call(kit_url,admin_token)==removed and removed['home_kit_url'] is None and removed['away_kit_url'] is None

                path=RPC+'adjudicate_match'
                resolution={'p_match_id':mid,'p_updated_at':match_revision(mid,admin_token),
                            'cause':'incomparecencia','loser':'away','reference':'RES-ENSAYO-01'}
                call(path,field_token,resolution,403)
                applied=call(path,admin_token,resolution)
                assert (applied['status'],applied['home_score'],applied['away_score'])==('finished',3,0)
                call(path,super_token,resolution,409)
                assert fixtures()==schedule_before
                with psycopg.connect('postgresql://postgres@'+local) as db:
                    assert db.execute('select actor::text from trofeu_private.corrections where match_id=%s and reason=%s',
                                      (mid,'incomparecencia · RES-ENSAYO-01')).fetchall()==[(admins[0],)]
                print(json.dumps({'ensayo':'panel privado','incidencias':1,'equipaciones_subidas_sustituidas_y_retiradas':2,
                                  'resoluciones_auditadas':1,'rechazos':5,'calendario_intacto':True}))
                if official_inventory:
                    operator,affected,team_id=games[2]
                    token=sessions[operator]
                    correction={'p_match_id':affected,'p_updated_at':match_revision(affected,admin_token),
                                'p_reason':'Acta corregida en simulacro'}
                    call(RPC+'reopen_match_score',token,correction,403)
                    reopened=call(RPC+'reopen_match_score',admin_token,correction)
                    assert reopened['status']=='live'
                    paused=status(affected,'suspended',token,match_revision(affected,token))
                    assert paused['status']=='suspended'
                    event(event_body(affected,team_id,'goal','ensayo-en-suspension'),token,422)
                    status(affected,'live',token,match_revision(affected,token))
                    status(affected,'finished',token,match_revision(affected,token))
                    _,affected,_=games[3]
                    equipment=call(path,admin_token,{'p_match_id':affected,'p_updated_at':match_revision(affected,admin_token),
                        'cause':'equipacion','loser':'home','reference':'RES-ENSAYO-EQUIPACION'})
                    assert (equipment['status'],equipment['home_score'],equipment['away_score'])==('finished',0,3)
                    assert fixtures()==schedule_before
                    print(json.dumps({'ensayo':'interrupción y rectificación','suspension_y_reanudacion':True,
                                      'evento_en_suspension_rechazado':True,'resolucion_equipacion':True,
                                      'rectificacion_solo_direccion':True,'calendario_intacto':True}))

        finally:
            if gateway:
                gateway.terminate();gateway.wait(timeout=5)
            server.shutdown()
            thread.join()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',default='trofeu_cert_nueve_campos')
    parser.add_argument('--verify-panel',action='store_true')
    args=parser.parse_args()
    run(args.database,args.verify_panel)
