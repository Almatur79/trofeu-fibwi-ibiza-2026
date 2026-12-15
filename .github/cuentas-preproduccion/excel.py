"""One private HTTPS roster trial with a temporary superadmin."""
from http.cookiejar import CookieJar
from io import BytesIO
import os
import re
import secrets
import sys
from time import sleep
from urllib.request import Request, build_opener
from uuid import UUID
from zipfile import ZipFile

from aprovisionar import CheckFailed, NoRedirect, PROFILE, RENDER, SUPABASE, get_config, http, login, mask, require
from certificar import close, session, unlock

TEAM = 'u11-02'
CATEGORY = 'u11'
PREFIX = 'Ensayo Excel 20261215'
EXISTING = '/api/plantillas/existing?team=' + TEAM
PREVIEW = '/api/plantillas/preview'
IMPORT = '/sandbox/rest/v1/rpc/import_roster'


def workbook(opener, headers):
    with opener.open(Request(RENDER + '/api/plantillas/template', headers=headers), timeout=30) as reply:
        original = reply.read(2_000_000)
    out = BytesIO()
    fixtures = {
        'xl/worksheets/sheet1.xml': (PREFIX + ' Jugador', '<c r="D2" t="n"><v>99</v></c>'),
        'xl/worksheets/sheet2.xml': (PREFIX + ' Técnico', '<c r="D2" t="inlineStr"><is><t>Entrenador</t></is></c>'),
    }
    with ZipFile(BytesIO(original)) as source, ZipFile(out, 'w') as destination:
        for name in source.namelist():
            value = source.read(name)
            if name in fixtures:
                label, fourth = fixtures.pop(name)
                cells = ''.join(f'<c r="{column}2" t="inlineStr"><is><t>{value}</t></is></c>'
                                for column, value in zip('ABC', (TEAM, CATEGORY, label)))
                value = value.replace(b'A1:D1', b'A1:D2').replace(
                    b'</sheetData>', f'<row r="2">{cells}{fourth}</row></sheetData>'.encode())
            destination.writestr(name, value)
    require(not fixtures, 'Faltan hojas en la plantilla descargada.')
    return out.getvalue()


def exercise(opener, headers):
    empty = {'players': [], 'coaches': []}
    require(http(opener, RENDER, EXISTING, headers=headers, stage='Leer plantilla antes') == empty,
            'El equipo de ensayo contiene una plantilla previa.')
    binary = {**headers, 'Content-Type': 'application/octet-stream'}
    http(opener, RENDER, PREVIEW, headers=binary, value=b'archivo incorrecto', status=422, stage='Rechazar XLSX inválido')
    preview = http(opener, RENDER, PREVIEW, headers=binary, value=workbook(opener, headers), stage='Vista previa real XLSX')
    def rows(sheet):
        heading, *values = preview[sheet]
        return [dict(zip(heading, row)) for row in values if any(value is not None for value in row)]

    players, coaches = rows('Jugadores'), rows('Entrenadores')
    require(len(players) == len(coaches) == 1, 'Vista previa inesperada.')
    require(http(opener, RENDER, EXISTING, headers=headers, stage='Confirmar que la vista previa no escribe') == empty,
            'La vista previa cambió la plantilla.')
    body = dict(p_team=TEAM, p_category=CATEGORY, p_players=players, p_coaches=coaches)
    http(opener, RENDER, IMPORT, headers=headers, value={**body, 'p_players': players * 2},
         status=422, stage='Rechazar dorsales duplicados')
    http(opener, RENDER, IMPORT, headers=headers, value={**body, 'p_category': 'u12'},
         status=422, stage='Rechazar categoría incorrecta')
    for count in (1, 0):
        result = http(opener, RENDER, IMPORT, headers=headers, value=body, stage='Confirmar y reenviar plantilla')
        require(result == {'players_inserted': count, 'coaches_inserted': count}, 'Importación o reenvío inesperado.')
    result = http(opener, RENDER, EXISTING, headers=headers, stage='Leer las filas persistidas')
    require([x['full_name'] for x in result['players']] == [PREFIX + ' Jugador']
            and [x['full_name'] for x in result['coaches']] == [PREFIX + ' Técnico'], 'Persistencia inesperada.')
    print('Excel descargado, validado, confirmado, releído y reenviado sin duplicados.', flush=True)


def main():
    key, invitation, phrase = get_config(os.environ.pop('TROFEU_PREPROD_AUTH_INPUT', ''))
    accounts = unlock(phrase)
    for role in ('admin', 'field_operator'):
        account = next(a for a in accounts if a['role'] == role)
        opener = session(invitation)
        headers = login(opener, account)
        try:
            http(opener, RENDER, EXISTING, headers=headers, status=403, stage='Denegar lectura de plantilla')
            http(opener, RENDER, IMPORT, headers=headers, value={}, status=403, stage='Denegar confirmación')
        finally:
            close(opener, headers)
    batch = os.environ.get('GITHUB_RUN_ID', '')
    require(re.fullmatch('[0-9]+', batch), 'ID de ejecución inválido.')
    admin = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))
    auth_headers = {'apikey': key}
    email = f'excel-{batch}@trofeu.example.invalid'
    password = secrets.token_urlsafe(27)
    mask(password)
    row = http(admin, SUPABASE, '/auth/v1/admin/users', headers=auth_headers,
               value={'email': email, 'password': password, 'email_confirm': True},
               status=(200, 201), stage='Crear identidad temporal')
    account = {'user_id': str(UUID(row['id'])), 'email': email, 'password': password}
    try:
        opener = session(invitation)
        headers = login(opener, account)
        try:
            for _ in range(60):
                rows = http(opener, RENDER, PROFILE, headers=headers, status=(200,403,401), stage='Esperar perfil SQL')
                if rows == [{'user_id': account['user_id'], 'role': 'superadmin'}]:
                    break
                sleep(4)
            else:
                raise CheckFailed('No se confirmó el rol temporal.')
            exercise(opener, headers)
        finally:
            close(opener, headers)
    finally:
        http(admin, SUPABASE, '/auth/v1/admin/users/' + account['user_id'], headers=auth_headers,
             method='DELETE', status=(200,204), stage='Retirar identidad temporal')
        print('Identidad temporal retirada.', flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except CheckFailed as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit('Fallo interno de la prueba Excel: ' + type(exc).__name__)
