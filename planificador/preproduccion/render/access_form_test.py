"""Exercise the real Render invitation handler with a synthetic credential and no database."""
import ast
import hashlib
import hmac
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pathlib
import re
import threading
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import unittest

SOURCE = pathlib.Path(__file__).with_name('servicio.py')
ORIGIN = 'https://app.trofeuibiza.com'
INVITATION = 'fixture-only-not-a-real-invitation-==+'


class ApiError(Exception):
    pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def preview_origin_for_host(self, _):
        return self.server.preview_origin

    def do_GET(self):
        self.dispatch('GET')

    def do_POST(self):
        self.dispatch('POST')

    def send(self, status, body, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.end_headers()
        self.wfile.write(body)


module = ast.parse(SOURCE.read_text())
names = {'FORM', 'COOKIE', 'access_page', 'valid_session', 'signature', 'PrivateHandler'}
parts = [node for node in module.body if getattr(node, 'name', '') in names or
         isinstance(node, ast.Assign) and any(getattr(target, 'id', '') in names for target in node.targets)]
exec(compile(ast.Module(body=parts, type_ignores=[]), str(SOURCE), 'exec'))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class InvitationForm(unittest.TestCase):
    def test_bad_invitation_returns_html_and_valid_invitation_sets_secure_cookie(self):
        with ThreadingHTTPServer(('127.0.0.1', 0), PrivateHandler) as server:
            server.preview_origin = 'https://trofeu-ibiza-preproduccion.onrender.com'
            server.invitation = INVITATION.encode()
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            opener = build_opener(NoRedirect())
            url = f'http://127.0.0.1:{server.server_port}/acceso'
            headers = {'Host': urlsplit(ORIGIN).netloc, 'Origin': ORIGIN}
            try:
                for value in ('fixture-rejected', f'  {INVITATION}\u00a0'):
                    request = Request(url, urlencode({'clave':value}).encode(), headers=headers)
                    with self.assertRaises(HTTPError) as outcome:
                        opener.open(request,timeout=5)
                    with outcome.exception as response:
                        if value == 'fixture-rejected':
                            self.assertEqual(response.code, 401)
                            self.assertEqual(response.headers.get_content_type(), 'text/html')
                            self.assertIsNone(response.headers.get('Content-Disposition'))
                            self.assertIsNone(response.headers.get('Set-Cookie'))
                            body = response.read().decode()
                            self.assertIn('role="alert"', body)
                            self.assertNotIn(value, body)
                        else:
                            self.assertEqual(response.code,303)
                            self.assertEqual(response.headers['Location'],'/')
                            cookie = SimpleCookie(response.headers['Set-Cookie'])[COOKIE]
                            self.assertTrue(cookie['secure'] and cookie['httponly'])
                            self.assertEqual(cookie['samesite'],'Strict')
                            self.assertTrue(valid_session(server.invitation, cookie.value, int(time.time())))
                            self.assertFalse(valid_session(server.invitation, cookie.value, int(time.time())+14400))
            finally:
                server.shutdown()
                worker.join()


if __name__ == '__main__':
    unittest.main()
