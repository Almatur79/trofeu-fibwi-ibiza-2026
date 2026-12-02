"""Provisión local. No acepta destinos distintos de los puertos de compose.yaml."""
import argparse
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import psycopg
from psycopg import sql

ACCOUNTS = ('admin', 'superadmin', 'campo')


def create_secrets(path):
    values = {k: secrets.token_hex(24) for k in ('DB_PASSWORD', 'AUTH_DB_PASSWORD', 'APP_DB_PASSWORD')}
    values['JWT_SECRET'] = secrets.token_hex(32)
    values.update({f'{user.upper()}_PASSWORD': secrets.token_urlsafe(18) for user in ACCOUNTS})
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'x', opener=lambda target, flags: os.open(target, flags, 0o600)) as stream:
        stream.writelines(f'{k}={v}\n' for k, v in values.items())


def provision_roles(values):
    with psycopg.connect(host='127.0.0.1', port=55432, dbname='postgres', user='supabase_admin', password=values['DB_PASSWORD']) as db:
        db.execute("set local log_statement = none")
        db.execute(sql.SQL("alter role supabase_auth_admin password {}").format(sql.Literal(values['AUTH_DB_PASSWORD'])))
        if not db.execute("select 1 from pg_roles where rolname='trofeu_app'").fetchone():
            db.execute(sql.SQL("create role trofeu_app login password {}").format(sql.Literal(values['APP_DB_PASSWORD'])))
        db.execute('create schema if not exists trofeu_private authorization trofeu_app')
        db.execute('revoke all on schema trofeu_private from public, anon, authenticated')


def admin_token(secret):
    def encode(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b'=')
    header = encode(b'{"alg":"HS256","typ":"JWT"}')
    payload = encode(json.dumps({'role': 'service_role', 'exp': int(time.time())+120}).encode())
    data = header+b'.'+payload
    return (data+b'.'+encode(hmac.digest(secret.encode(), data, hashlib.sha256))).decode()


def provision_accounts(values):
    headers = {'Authorization': 'Bearer '+admin_token(values['JWT_SECRET']), 'Content-Type': 'application/json'}
    for user in ACCOUNTS:
        body = {'email':f'{user}@trofeu.test', 'password': values[f'{user.upper()}_PASSWORD'], 'email_confirm': True}
        req = Request('http://127.0.0.1:55999/admin/users', headers=headers, data=json.dumps(body).encode())
        try:
            with urlopen(req, timeout=10) as response:
                response.read()
        except HTTPError as exc:
            detail=json.load(exc)
            if detail.get('error_code') not in ('email_exists','user_already_exists'):
                raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('step', choices=('secrets', 'roles', 'accounts'))
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.step == 'secrets':
        create_secrets(args.file)
    else:
        values = dict(line.split('=', 1) for line in args.file.read_text().splitlines())
        (provision_roles if args.step == 'roles' else provision_accounts)(values)


if __name__ == '__main__':
    main()
