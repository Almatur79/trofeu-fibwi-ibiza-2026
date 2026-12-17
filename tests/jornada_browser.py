"""Jornada browser recovery and JPEG evidence against a disposable loopback clone."""
import argparse
import base64
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
from urllib.request import urlopen

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
import psycopg
from psycopg.rows import dict_row

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
import modelo
from servidor import ApiError, App, Handler

DSN_PREFIX='postgresql://postgres@127.0.0.1:55432/'


def run(out,database,desktop=False):
    dsn=DSN_PREFIX+database
    out.mkdir(parents=True,exist_ok=True)
    with psycopg.connect(dsn,row_factory=dict_row) as db:
        assert db.execute('select count(*) n from public.matches').fetchone()['n']==143
        teams={mid:f'Equipo de ensayo {i:02}' for i,mid in enumerate(sorted(modelo.TEAMS),1)}
        for mid,label in teams.items():
            modelo.TEAMS[mid]['name']=label
            db.execute('update public.teams set name=%s,crest_url=null,photo_url=null where id=%s',(label,mid))
            db.execute("update trofeu_private.catalog set payload=(payload::jsonb||jsonb_build_object('name',%s::text,'crest_url',null,'photo_url',null))::text where kind='teams' and id=%s",(label,mid))
        users={r['role']:r['user_id'] for r in db.execute("""select distinct on (u.role) u.role,u.user_id::text
             from public.user_roles u
             where u.role<>'field_operator' or exists (select 1 from public.field_assignments a where a.user_id=u.user_id and a.pitch_id='rafel1')
             order by u.role,u.user_id""")}
        group=db.execute("""select id,home_team_id,category_id from public.matches m where phase='group' and pitch_id='rafel1'
              and not exists(select 1 from public.match_events e where e.match_id=m.id) order by id limit 1""").fetchone()
        db.execute("select set_config('request.jwt.claim.sub',%s,true)",(users['superadmin'],))
        db.execute("""select public.import_roster(%s,%s,jsonb_build_array(jsonb_build_object(
            'team_id',%s::text,'category_id',%s::text,'full_name','Jugador ficticio','shirt_number',9)),'[]')""",
            (group['home_team_id'],group['category_id'],group['home_team_id'],group['category_id']))
        now=datetime.now(timezone.utc).isoformat()
        payload=dict(status='live',scoring_mode='events',home_score=0,away_score=0,home_fair_play=0,
                     away_fair_play=0,home_penalties=None,away_penalties=None,updated_at=now)
        db.execute("""update public.matches set status='live',scoring_mode='events',home_score=0,away_score=0,
                     home_fair_play=0,away_fair_play=0,updated_at=%s where id=%s""",(now,group['id']))
        db.execute('update trofeu_private.scores set payload=%s where id=%s',(json.dumps(payload),group['id']))
        picture=BytesIO()
        kit=Image.new('RGBA',(72,80))
        ImageDraw.Draw(kit).polygon([(24,10),(30,14),(42,14),(48,10),(67,27),(57,41),(49,34),
                                    (49,72),(23,72),(23,34),(15,41),(5,27)],fill=(31,119,204,255))
        kit.save(picture,'WEBP')
        image='data:image/webp;base64,'+base64.b64encode(picture.getvalue()).decode()
        db.execute("""insert into public.team_kits(team_id,home_kit_url) values (%s,%s)
          on conflict(team_id) do update set home_kit_url=excluded.home_kit_url""",(group['home_team_id'],image))

    class FakeIdentity(Handler):
        def supabase_auth(self,path,body=None,token=None):
            if path.startswith('/token') and body and body.get('password')=='jornada-ficticia':
                role=body.get('email','').split('@')[0]
                if role in users:
                    return {'access_token':role,'token_type':'bearer','expires_in':900,'user':{'id':users[role]}}
            if path=='/user' and token in users:
                return {'id':users[token]}
            if path.startswith('/logout'):
                return {}
            raise ApiError(401,'Sesión de ensayo no válida.')

        def log_message(self,*args):
            pass

    with App(('127.0.0.1',0),dsn,None,auth_url='https://xlazediodcplxnkusakb.supabase.co/auth/v1',integrated=True) as server:
        server.RequestHandlerClass=FakeIdentity
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        origin=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw, tempfile.TemporaryDirectory() as profile:
                def accept_dialog(dialog):
                    dialog.accept()

                def start(width=390):
                    if desktop:
                        width=1440
                    browser=pw.chromium.launch_persistent_context(profile,executable_path='/usr/bin/chromium',
                        viewport={'width':width,'height':900 if desktop else 844},is_mobile=not desktop,has_touch=not desktop,args=['--no-sandbox'])
                    page=browser.pages[0]
                    page.on('dialog',accept_dialog)
                    page.goto(origin)
                    page.wait_for_function("document.querySelector('#total-matches')?.textContent==='143'")
                    assert page.locator('#total-matches').text_content()=='143'
                    return browser,page

                def login(page,role):
                    page.get_by_role('button',name='Acceso organización',exact=True).click()
                    page.locator('input[type=email]').fill(role+'@ensayo.test')
                    page.get_by_label('Contraseña',exact=True).fill('jornada-ficticia')
                    page.get_by_role('button',name='Iniciar sesión',exact=True).click()

                def shot(page,name,target=None,crop=False):
                    size=page.viewport_size
                    for width in ((1440,) if desktop else (390,412)):
                        page.set_viewport_size({**size,'width':width})
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(name,width)
                    page.set_viewport_size(size)
                    if target:
                        target.scroll_into_view_if_needed()
                    surface=target if crop else page
                    surface.screenshot(path=str(out/f'{name}.jpg'),type='jpeg',quality=78)

                browser,page=start()
                shot(page,'01-portada')
                page.locator('#cat').select_option(label=next(c['name'] for c in modelo.DATA['categories'] if c['id']==group['category_id']))
                page.locator('#nav button').nth(1).click()
                shot(page,'02-partidos',page.locator('#content'))
                group_label=next(c['name'] for c in modelo.DATA['categories'] if c['id']==group['category_id'])
                page.locator('#cat').select_option(label=next(c['name'] for c in modelo.DATA['categories'] if c['id']!=group['category_id']))
                bracket=page.locator('#content small').filter(has_text='Final ·').last
                shot(page,'04-eliminatorias',bracket)
                page.locator('#cat').select_option(label=group_label)
                page.locator('#nav button').nth(2).click()
                shot(page,'03-clasificaciones',page.locator('#content'))
                page.locator('#nav button').nth(3).click()
                page.get_by_role('button',name=teams[group['home_team_id']],exact=True).first.click()
                shot(page,'05-ficha-equipo',page.get_by_role('heading',name=teams[group['home_team_id']]))
                page.get_by_role('img',name='Primera equipación').wait_for()
                shot(page,'06-equipaciones',page.get_by_role('heading',name='Equipaciones oficiales').locator('..'),crop=True)
                login(page,'field_operator')
                panel=page.locator('.operator-panel')
                panel.locator('select').first.select_option(group['id'])
                goal=panel.get_by_role('button',name='⚽ Gol',exact=True).first
                goal.wait_for()
                panel.get_by_label('Jugador de '+teams[group['home_team_id']]).select_option(group['home_team_id']+'-9')
                shot(page,'07-operador-campo',goal)
                page.remove_listener('dialog',accept_dialog)
                page.once('dialog',lambda dialog:dialog.dismiss())
                goal.click()
                panel.get_by_role('status').get_by_text('Operación cancelada').wait_for()
                with psycopg.connect(dsn) as db:
                    assert db.execute('select count(*) from public.match_events where match_id=%s',(group['id'],)).fetchone()[0]==0
                page.on('dialog',accept_dialog)
                panel.get_by_label('Jugador de '+teams[group['home_team_id']]).select_option(group['home_team_id']+'-9')
                first=[]

                def drop(route):
                    first.append(route.request.post_data_json['p_request_id'])
                    assert route.fetch().status==200
                    route.abort('internetdisconnected')

                page.route('**/rpc/operator_add_event',drop,times=1)
                goal.evaluate('(button) => { button.click(); button.click(); }')
                page.get_by_text('Pendiente de confirmación',exact=False).first.wait_for()
                browser.close()

                browser,page=start(412)
                login(page,'field_operator')
                retry=page.get_by_role('button',name='Reintentar · '+group['id'])
                retry.wait_for()
                page.route('**/rpc/operator_add_event',lambda route:route.fulfill(status=401,
                    content_type='application/json',body='{"message":"Sesión caducada de ensayo"}'),times=1)
                retry.click()
                page.get_by_text('Sesión caducada. Vuelve a entrar.',exact=False).first.wait_for()
                page.reload()
                login(page,'field_operator')
                with page.expect_request('**/rpc/operator_add_event') as transmission:
                    retry.click()
                assert len(first)==1 and transmission.value.post_data_json['p_request_id']==first[0]
                retry.wait_for(state='hidden')
                with psycopg.connect(dsn) as db:
                    assert db.execute('select home_score from public.matches where id=%s',(group['id'],)).fetchone()[0]==1
                    assert db.execute('select count(*) from public.match_events where match_id=%s',(group['id'],)).fetchone()[0]==1
                    assert db.execute("""select count(*) from public.match_events e join public.players p on p.id=e.player_id
                          where e.match_id=%s and p.shirt_number=9 and not p.published""",(group['id'],)).fetchone()[0]==1
                browser.close()

                browser,page=start(412)
                login(page,'superadmin')
                shot(page,'08-administracion',page.get_by_role('heading',name='Panel privado'))
                page.get_by_role('button',name='Importar plantillas',exact=True).click()
                shot(page,'09-importador-excel',page.get_by_role('heading',name='Importar plantilla',exact=True))
                browser.close()

        finally:
            server.shutdown()
            thread.join()
    with App(('127.0.0.1',0),dsn,None,auth_url='http://127.0.0.1:1',integrated=True) as restarted:
        thread=Thread(target=restarted.serve_forever,daemon=True)
        thread.start()
        try:
            with urlopen(f'http://127.0.0.1:{restarted.server_port}/api/publico',timeout=5) as reply:
                row=next(row for row in json.load(reply)['matches'] if row['id']==group['id'])
                assert row['home_score']==1
        finally:
            restarted.shutdown()
            thread.join()
    print('Chromium: 9 JPG; '+('1440 px, escritorio' if desktop else '390 y 412 px, móvil')+
          '; cierre, reapertura, 401, recarga y reenvío; gol y dorsal conservados tras reinicio del servidor.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images',type=Path)
    parser.add_argument('--database',choices=('trofeu_cert_jornada_browser','trofeu_cert_jornada_browser_final','trofeu_cert_jornada_browser_capturas','trofeu_cert_jornada_browser_cierre','trofeu_cert_jornada_browser_auditoria','trofeu_cert_jornada_browser_visual','trofeu_cert_jornada_browser_certmovil','trofeu_cert_jornada_browser_certdesktop'),default='trofeu_cert_jornada_browser')
    parser.add_argument('--desktop',action='store_true')
    args=parser.parse_args()
    run(args.images,args.database,args.desktop)
