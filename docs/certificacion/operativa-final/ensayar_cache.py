"""Loopback-only test of the deployed gateway, Python and a disposable Postgres calendar."""
from contextlib import contextmanager
import base64
import gzip
from io import BytesIO
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg
from openpyxl import load_workbook
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'calendario-145'))
sys.path.insert(0,str(HERE.parents[2]/'planificador'))
from ensayar_migracion import DSN, insert
from preproduccion.render.servicio import COOKIE, PrivateHandler, signature
from servidor import ApiError, App

HOST='fixture.onrender.com'
ORIGIN='https://'+HOST
INVITATION='synthetic-invitation-never-use-on-render'


@contextmanager
def local_gateway(app, public_view=False):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    gateway=subprocess.Popen([os.environ['TROFEU_CERT_PASARELA'],'-listen',f'127.0.0.1:{port}',
                              '-backend',f'127.0.0.1:{app.server_port}','-render-private-host',HOST]+
                             (['-render-public-view','-render-public-squads'] if public_view else []),
                             env={'PREPROD_INVITATION':INVITATION})
    serving=threading.Thread(target=app.serve_forever,daemon=True)
    serving.start()
    try:
        for _ in range(50):
            try:
                with urlopen(f'http://127.0.0.1:{port}/healthz',timeout=.5) as response:
                    assert response.headers['X-Trofeu-Gateway']=='private-v1'
                break
            except URLError:
                time.sleep(.05)
        else:
            raise AssertionError('La pasarela local no respondió.')
        yield f'http://127.0.0.1:{port}'
    finally:
        gateway.terminate()
        gateway.wait(timeout=5)
        app.shutdown()
        serving.join()


def main():
    public_view=os.environ.get('TROFEU_CERT_PUBLIC_VIEW')=='1'
    data=json.loads((HERE.parent/'calendario-145'/'inventario.json').read_text())
    identities={'fixture-superadmin':('superadmin',str(uuid4())),
                'fixture-operator':('field_operator',str(uuid4()))}
    with psycopg.connect(DSN) as db:
        assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()==(0,)
        db.execute("insert into public.pitches(id,venue_id,name,formats) values "
                   "('kiko1','kiko','Kiko Serra 1','{7,8}'),('kiko2','kiko','Kiko Serra 2','{7,8}')")
        db.execute('delete from public.matches')
        db.execute('delete from public.teams')
        insert(db,'teams',data['equipos'])
        insert(db,'matches',data['partidos'])
        for role,uid in identities.values():
            db.execute('insert into auth.users(id) values (%s)',(uid,))
            db.execute('insert into public.user_roles(user_id,role) values (%s,%s)',(uid,role))
        db.execute("update trofeu_private.workspace set published='{}' where id=1")

    with psycopg.connect(DSN,autocommit=True) as db:
        db.execute("update trofeu_private.preprod_identity set project_ref='xlazediodcplxnkusakb'")
        db.execute((HERE.parents[2]/'fixes'/'team_crests_private.sql').read_text())
        if public_view:
            db.execute((HERE.parents[2]/'fixes'/'team_kits_schema.sql').read_text())
            db.execute("""insert into public.players(team_id,shirt_number,full_name,published)
              values ('u11-penya-independent',97,'Fixture visible',true),
                     ('u11-penya-independent',98,'Fixture privada',false)""")
            # The historical disposable seed predates the dedicated coaches schema.
            db.execute((HERE.parents[2]/'fixes'/'roster_coaches_schema.sql').read_text())
            db.execute("""insert into public.coaches(team_id,full_name,role,published)
              values ('u11-penya-independent','Fixture técnico visible','técnico',true),
                     ('u11-penya-independent','Fixture técnico privado','técnico',false)""")

    class FixtureAuth(PrivateHandler):
        def supabase_auth(self,path,body=None,token=None):
            if path=='/user' and token in identities:
                return {'id':identities[token][1]}
            raise ApiError(401,'Sesión de ensayo inválida.')

        def log_message(self,*args):
            pass

    with App(('127.0.0.1',0),DSN,None,ORIGIN,'https://xlazediodcplxnkusakb.supabase.co/auth/v1',True) as app:
        app.invitation=INVITATION.encode()
        app.RequestHandlerClass=FixtureAuth
        with local_gateway(app, public_view) as base:
            issued=str(int(time.time()))
            cookie=f'{COOKIE}={issued}.{signature(INVITATION.encode(),issued)}'

            def call(path,body=None,token=None,expect=200,invited=True):
                headers={'Host':HOST,'Origin':ORIGIN,'Accept-Encoding':'gzip'}
                if invited:
                    headers['Cookie']=cookie
                if token:
                    headers['Authorization']='Bearer '+token
                if body is not None:
                    headers['Content-Type']='application/json'
                if isinstance(body,bytes):
                    headers['Content-Type']='application/octet-stream'
                req=Request(base+path,data=body if isinstance(body,bytes) else (
                    None if body is None else json.dumps(body).encode()),headers=headers)
                try:
                    response=urlopen(req,timeout=8)
                except HTTPError as err:
                    response=err
                with response:
                    assert response.status==expect,(path,response.status,expect)
                    raw=response.read()
                    if response.headers.get('Content-Encoding')=='gzip':
                        raw=gzip.decompress(raw)
                    return json.loads(raw) if response.headers.get_content_type()=='application/json' else raw

            def wait_for_snapshot(predicate):
                deadline=time.monotonic()+9
                while time.monotonic()<deadline:
                    view=call('/api/publico',invited=not public_view)
                    if predicate(view):
                        return view
                    time.sleep(.15)
                raise AssertionError('La actualización pública no apareció dentro del margen de prueba.')

            snapshot=call('/api/publico',invited=not public_view)
            assert snapshot['matchCount']==145 and len(snapshot['teams'])==53
            if public_view:
                assert b'Trofeu' in call('/',invited=False)
                roster=call('/api/plantilla-publicada?team=u11-penya-independent',invited=False)
                assert roster['players']==[{'shirt_number':97,'full_name':'Fixture visible'}],roster
                assert roster['coaches']==[{'full_name':'Fixture técnico visible','role':'técnico'}],roster
                call('/api/equipaciones?team=u11-penya-independent',invited=False)
                for path in ('/api/organizacion/premios','/api/planificador/state','/api/plantillas/existing?team=u11-penya-independent','/sandbox/rest/v1/players'):
                    call(path,expect=401,invited=False)
                call('/api/planificador/score',{},expect=401,invited=False)
            else:
                call('/api/publico',expect=401,invited=False)
            captain='fixture-superadmin'
            template=call('/api/plantillas/template',token=captain)
            assert template.startswith(b'PK')
            call('/api/plantillas/template',token='fixture-operator',expect=403)
            workbook=load_workbook(BytesIO(template))
            sheet=workbook['Jugadores']
            sheet.append(['u11-penya-independent','u11','Équipe Fictícia',8])
            excel=BytesIO()
            workbook.save(excel)
            preview=call('/api/plantillas/preview',excel.getvalue(),token=captain)
            assert 'Équipe Fictícia' in json.dumps(preview,ensure_ascii=False)
            call('/api/plantillas/preview',excel.getvalue(),token='fixture-operator',expect=403)
            team='u11-penya-independent'
            art=BytesIO()
            Image.new('RGB',(32,32),(25,60,90)).save(art,'PNG')
            crest={'team':team,'source':None,'revision':None,
                   'image':'data:image/png;base64,'+base64.b64encode(art.getvalue()).decode()}
            call('/api/escudos',crest,token='fixture-operator',expect=403)
            cached=call('/api/publico',invited=not public_view)
            assert not next(t for t in cached['teams'] if t['id']==team).get('crest_url')
            saved=call('/api/escudos',crest,token=captain)
            current=wait_for_snapshot(lambda view: any(t['id']==team and
                t.get('crest_revision')==saved['revision'] for t in view['teams']))
            badge=next(t for t in current['teams'] if t['id']==team)
            assert badge.get('crest_revision')==saved['revision'],'La caché sirvió un escudo anterior tras guardar.'
            assert call(badge['crest_url']).startswith(b'RIFF')
            if public_view:
                assert call(badge['crest_url'],invited=False).startswith(b'RIFF')
            else:
                call(badge['crest_url'],expect=401,invited=False)
            schedule={m['id']:(m['kickoff_at'],m['pitch_id']) for m in snapshot['matches']}
            members=[t['id'] for t in sorted(data['equipos'],key=lambda t:t['id']) if t['category_id']=='u9']
            group=[m for m in data['partidos'] if m['category_id']=='u9' and m['phase']=='group']
            revision=call('/api/planificador/state',token=captain)['revision']
            for game in group:
                home_won=members.index(game['home_team_id'])<members.index(game['away_team_id'])
                score={'status':'finished','home_score':2 if home_won else 0,'away_score':0 if home_won else 2}
                write={'match':game['id'],'revision':revision,'score':score}
                call('/api/planificador/score',write,token=captain)
                revision+=1
                snapshot=wait_for_snapshot(lambda view: any(row['id']==game['id'] and
                    all(row[k]==v for k,v in score.items()) for row in view['matches']))
            table=next(g for g in snapshot['groups'] if g['category']=='u9' and g['group']=='A')
            assert table['complete'] and table['order']==members
            semis={m['id']:m for m in snapshot['matches'] if m['id'] in ('u9-sf1','u9-sf2')}
            assert [(semis[k]['home_team_id'],semis[k]['away_team_id']) for k in ('u9-sf1','u9-sf2')]==[
                (members[0],members[3]),(members[1],members[2])]
            call('/api/planificador/score',write,token=captain,expect=409)
            assert call('/api/publico',invited=not public_view)==snapshot
            assert {m['id']:(m['kickoff_at'],m['pitch_id']) for m in snapshot['matches']}==schedule
            if public_view:
                call('/api/planificador/state',token=captain,expect=401,invited=False)
                assert call('/api/publico',invited=False)==snapshot
            else:
                call('/api/publico',expect=401,invited=False)
    print(json.dumps({'partidos':145,'escrituras_de_grupo':len(group),'semifinales_actualizadas':2,
                      'actualizacion_acotada_cache':True,'revision_obsoleta_rechazada':True,
                      'plantilla_superadmin_zip':True,'vista_previa_excel_sintetico':True,
                      'plantilla_operador_403':True,'escudo_superadmin_y_cache':True,'escudo_operador_403':True,
                      'sin_invitacion_401_con_cache_caliente':not public_view,
                      'modo_publico_con_plantillas_y_escudos':public_view,'auth':'simulada localmente'}))


if __name__=='__main__':
    main()

