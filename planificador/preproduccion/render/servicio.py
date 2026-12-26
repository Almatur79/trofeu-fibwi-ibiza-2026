"""Render entry point, restricted to an explicitly identified test project."""

import hashlib
import hmac
from http.cookies import CookieError, SimpleCookie
import os
from pathlib import Path
import re
import sys
import subprocess
import signal
from threading import Event, Thread
import time
from urllib.parse import parse_qs, quote, urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from servidor import ApiError, App, Handler, SPORT, connect

PRODUCTION = 'jhuxoubelvwdeipqahry'
COOKIE = '__Host-trofeu-ensayo'
CA = Path('/etc/secrets/supabase-ca.crt')
FORM = """<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin">
<title>Acceso privado · Trofeu fibwi Ibiza</title>
<style>
body{{margin:0;background:#141a3e;color:white;font:1rem system-ui,sans-serif}}
main{{max-width:28rem;margin:10vh auto;padding:1.5rem}}
label,input,button{{display:block}} input,button{{box-sizing:border-box;width:100%;margin:.75rem 0;padding:.75rem;font:inherit;border-radius:.5rem}}
button{{background:#ffd13d;color:#141a3e;font-weight:bold;border:0}} [role=alert]{{color:#ffdc76}}
</style>
<main><h1>Acceso privado</h1><p>Introduce la invitación privada de acceso al Trofeu.</p>{message}
<form method="post" action="/acceso" autocomplete="off">
<label for="clave">Clave de invitación</label>
<input id="clave" type="password" name="clave" required autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false">
<button type="submit">Entrar</button></form></main></html>"""


def access_page(message=''):
    alert = f'<p role="alert">{message}</p>' if message else ''
    return FORM.format(message=alert).encode('utf-8')


def settings(env):
    ref = env.get('PREPROD_SUPABASE_REF', '')
    host = env.get('PREPROD_POOLER_HOST', '')
    origin = env.get('RENDER_EXTERNAL_URL', '')
    password = env.get('PREPROD_DB_PASSWORD', '')
    invitation = env.get('PREPROD_INVITATION', '')
    key = env.get('PREPROD_SUPABASE_KEY', '')
    if not re.fullmatch('[a-z0-9]{20}',ref) or ref==PRODUCTION:
        raise ValueError('Referencia Supabase de pruebas obligatoria. Producción está bloqueada.')
    if not re.fullmatch(r'[a-z0-9-]+\.pooler\.supabase\.com',host):
        raise ValueError('Introduce el host del Session pooler de Supabase.')
    if not re.fullmatch(r'https://[a-z0-9-]+\.onrender\.com',origin):
        raise ValueError('Falta el origen HTTPS asignado por Render.')
    if len(password)<16 or not re.fullmatch(r'[!-~]{32,128}',invitation) or not key.startswith('sb_publishable_'):
        raise ValueError('Faltan credenciales de pruebas o la invitación tiene formato inválido.')
    dsn=f'postgresql://trofeu_preprod.{ref}:{quote(password,safe="")}@{host}:5432/postgres?sslmode=verify-full&sslrootcert={CA}'
    return ref,origin,dsn,key,invitation.encode()


def spectator_flags(env):
    """An absent switch is always closed; reject unknown or inconsistent values."""
    view=env.get('TROFEU_PUBLIC_VIEW','off')
    squads=env.get('TROFEU_PUBLIC_SQUADS','off')
    if view not in ('off','on') or squads not in ('off','on') or (squads=='on' and view!='on'):
        raise ValueError('Configuración de apertura pública inválida.')
    deadline=env.get('TROFEU_PUBLIC_UNTIL','')
    if view=='off':
        if deadline:
            raise ValueError('Configuración de apertura pública inválida.')
        return []
    if not deadline:
        raise ValueError('Configuración de apertura pública inválida: falta la fecha de cierre.')
    return ['-render-public-view','-render-public-until',deadline] + (['-render-public-squads'] if squads=='on' else [])


def signature(key,issued):
    return hmac.new(key,('trofeu-preprod:'+issued).encode(),hashlib.sha256).hexdigest()


def valid_session(key,value,now):
    if not re.fullmatch(r'[0-9]{1,12}\.[a-f0-9]{64}',value):
        return False
    issued,mac=value.split('.')
    return 0<=now-int(issued)<14400 and hmac.compare_digest(signature(key,issued),mac)


class PrivateHandler(Handler):
    def preview_origin_for_host(self, host):
        origin = super().preview_origin_for_host(host)
        if origin == 'https://trofeu-ibiza-preproduccion.onrender.com' and host == 'app.trofeuibiza.com':
            return 'https://app.trofeuibiza.com'
        return origin

    def do_HEAD(self):
        if urlsplit(self.path).path in ('/', '/healthz'):
            self.respond('GET')
        else:
            self.send(405,b'', 'text/plain; charset=utf-8')

    def authenticate(self, admin=False):
        if self._individual_auth is None:
            return super().authenticate(admin)
        if admin and self._individual_auth[0]['role'] not in SPORT:
            raise ApiError(403,'El cambio requiere el rol de administrador.')
        return self._individual_auth

    def individual_route(self, method, path, host):
        if (self.server.preview_origin!='https://trofeu-ibiza-preproduccion.onrender.com'
                or host!='app.trofeuibiza.com' or method not in ('GET','POST','PATCH')):
            return False
        if not re.fullmatch(r'(/[A-Za-z0-9_-]+)+',path):
            return False
        return path in ('/sandbox/auth/v1/logout','/api/escudos','/api/equipaciones') or path.startswith(
            ('/sandbox/rest/v1/','/api/organizacion/','/api/planificador/','/api/plantillas/'))

    def dispatch(self,method):
        self._individual_auth=None
        path=urlsplit(self.path).path
        if method=='GET' and path=='/healthz':
            return self.send(200,b'OK','text/plain; charset=utf-8')
        host=self.headers.get('Host')
        origin=self.preview_origin_for_host(host)
        if host!=urlsplit(origin).netloc:
            raise ApiError(403,'Origen inválido.')
        if method in ('POST','PATCH') and self.headers.get('Origin')!=origin:
            if path=='/acceso':
                return self.send(403,access_page('Vuelve a abrir el acceso en este mismo dominio e inténtalo de nuevo.'),'text/html; charset=utf-8')
            raise ApiError(403,'Origen inválido.')
        if path=='/acceso':
            if method=='GET':
                return self.send(200,access_page(),'text/html; charset=utf-8')
            if method!='POST':
                return self.send(405,access_page('Abre el formulario de acceso y vuelve a intentarlo.'),'text/html; charset=utf-8')
            size=self.headers.get('Content-Length','')
            if self.headers.get_content_type()!='application/x-www-form-urlencoded' or not re.fullmatch(r'[0-9]{1,4}',size) or not 1<=int(size)<=512:
                return self.send(400,access_page('Abre el formulario e introduce la invitación de nuevo.'),'text/html; charset=utf-8')
            values=parse_qs(self.rfile.read(int(size)).decode('utf-8','replace')).get('clave',[])
            credential=values[0].strip() if len(values)==1 else ''
            key=self.server.invitation
            if not hmac.compare_digest(credential.encode(),key):
                return self.send(401,access_page('Invitación inválida. Comprueba que has usado la invitación privada vigente y vuelve a intentarlo.'),'text/html; charset=utf-8')
            issued=str(int(time.time()))
            self.send_response(303)
            self.send_header('Location','/')
            self.send_header('Set-Cookie',f'{COOKIE}={issued}.{signature(key,issued)}; Path=/; Max-Age=14400; Secure; HttpOnly; SameSite=Strict')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        cookies=SimpleCookie()
        try:
            cookies.load(self.headers.get('Cookie',''))
        except CookieError:
            cookies.clear()
        if COOKIE not in cookies or not valid_session(self.server.invitation,cookies[COOKIE].value,int(time.time())):
            if (self.server.preview_origin=='https://trofeu-ibiza-preproduccion.onrender.com'
                    and host=='app.trofeuibiza.com' and method=='POST' and path=='/sandbox/auth/v1/token'):
                return super().dispatch(method)
            if self.individual_route(method,path,host):
                self._individual_auth=super().authenticate()
                return super().dispatch(method)
            if method=='GET' and path=='/':
                return self.send(401,access_page(),'text/html; charset=utf-8')
            raise ApiError(401,'Acceso de preproducción requerido.')
        return super().dispatch(method)


def main():
    print('Arranque: validando configuración', flush=True)
    ref,origin,dsn,key,invitation=settings(os.environ)
    spectator=spectator_flags(os.environ)
    print('Arranque: configuración válida', flush=True)
    if not CA.is_file():
        raise ValueError('Falta el archivo secreto supabase-ca.crt.')
    print('Arranque: certificado presente; conexión TLS', flush=True)
    with connect(dsn) as db:
        print('Arranque: conexión establecida', flush=True)
        mark=db.execute('select project_ref from trofeu_private.preprod_identity where id=1').fetchone()
        if not mark or mark['project_ref']!=ref:
            raise RuntimeError('La base no está identificada como este proyecto de pruebas.')
    print('Arranque: identidad de pruebas validada', flush=True)
    from audiencia_pg import PersistentAudience
    with App(('127.0.0.1',0),dsn,None,origin,f'https://{ref}.supabase.co/auth/v1',True,key) as app:
        app.invitation=invitation
        app.audience=PersistentAudience(dsn)
        app.RequestHandlerClass=PrivateHandler
        serving=Thread(target=app.serve_forever,daemon=True)
        serving.start()
        stopped=Event()
        signal.signal(signal.SIGTERM,lambda *_:stopped.set())
        signal.signal(signal.SIGINT,lambda *_:stopped.set())
        gateway=None
        try:
            gateway=subprocess.Popen(['/usr/local/bin/trofeu-gateway',
                '-listen','0.0.0.0:'+str(int(os.getenv('PORT','10000'))),
                '-backend',f'127.0.0.1:{app.server_port}',
                '-render-private-host',urlsplit(origin).netloc]+spectator,
                env={'PREPROD_INVITATION':invitation.decode()})
            while not stopped.wait(.25):
                if gateway.poll() is not None:
                    raise RuntimeError('La pasarela privada se detuvo.')
        finally:
            if gateway and gateway.poll() is None:
                gateway.terminate()
                try:
                    gateway.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    gateway.kill()
                    gateway.wait()
            app.shutdown()
            serving.join()
            app.audience.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        # Never emit raw exception messages: they may contain credentials.
        msg = str(exc).lower()
        reason = 'error no clasificado'
        for needle, label in (
            ('certificate verify failed', 'verificación TLS fallida'),
            ('certificate', 'error de certificado TLS'),
            ('password authentication failed', 'autenticación de base de datos rechazada'),
            ('tenant or user not found', 'usuario o tenant del pooler no encontrado'),
            ('permission denied', 'permisos insuficientes'),
            ('timeout', 'tiempo de conexión agotado'),
            ('connection refused', 'conexión rechazada'),
            ('referencia supabase', 'referencia de pruebas inválida'),
            ('configuración de apertura pública', 'configuración de apertura pública inválida'),
            ('session pooler', 'host del pooler inválido'),
            ('origen https', 'origen HTTPS inválido'),
            ('faltan credenciales', 'formato de credenciales inválido'),
            ('archivo secreto', 'certificado ausente'),
            ('base no está identificada', 'identidad de pruebas incorrecta'),
        ):
            if needle in msg:
                reason = label
                break
        sys.exit('Preproducción no iniciada: ' + reason + ' (' + type(exc).__name__ + ')')

