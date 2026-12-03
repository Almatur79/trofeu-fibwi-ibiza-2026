"""Create fresh local credentials and a disposable full tournament demonstration."""

import argparse
import json
import os
from pathlib import Path
import secrets
from urllib.request import Request, urlopen

import psycopg
from psycopg import sql

from preparar import admin_token

ROOT = Path(__file__).resolve().parents[1]
NAME = 'trofeu_preprod_demostracion'
AUTH = 'http://127.0.0.1:55999'
ROLES = ('superadmin', 'admin', 'competition', 'field_operator', 'communication', 'advertising')


def prepare(settings, base, credentials):
    config = dict(line.split('=', 1) for line in settings.read_text().splitlines() if '=' in line)
    connection = dict(host='127.0.0.1', port=55432, user='supabase_admin', password=config['DB_PASSWORD'])
    worker = NAME+'_worker'
    login = NAME+'_login'
    password = secrets.token_urlsafe(27)
    accounts = {}
    if credentials.exists():
        raise ValueError('Elige un archivo privado nuevo.')
    with psycopg.connect(**connection, dbname='postgres', autocommit=True) as db:
        db.execute(sql.SQL('create database {}').format(sql.Identifier(NAME)))
    with psycopg.connect(**connection, dbname=NAME) as db:
        db.execute(base.read_text())
        folder = ROOT/'produccion'
        for part in ('reducir_privilegios', 'integrar_operacion', 'auditar_cambios'):
            migration, = sorted((folder/'migraciones').glob(f'*{part}*'))
            db.execute(migration.read_text().replace('trofeu_worker',worker))
        db.execute((folder/'comprobar-integracion.sql').read_text().replace('trofeu_worker',worker))
        db.execute(sql.SQL('create role {} login password {}').format(sql.Identifier(login),sql.Literal(password)))
        db.execute(sql.SQL('grant {} to {}').format(sql.Identifier(worker),sql.Identifier(login)))
        for role in ROLES:
            email=f'{role}-{secrets.token_hex(4)}@trofeu.test'
            key=secrets.token_urlsafe(20)
            data=json.dumps({'email':email,'password':key,'email_confirm':True}).encode()
            request=Request(AUTH+'/admin/users',data=data,headers={
                'Authorization':'Bearer '+admin_token(config['JWT_SECRET']), 'Content-Type':'application/json'})
            with urlopen(request,timeout=10) as response:
                uid=json.load(response)['id']
            db.execute('insert into auth.users values (%s)',(uid,))
            db.execute('insert into public.user_roles values (%s,%s)',(uid,role))
            accounts[role]={'id':uid,'email':email,'password':key}
        db.execute("insert into public.field_assignments(user_id,pitch_id) values (%s,'rafel1')",
                   (accounts['field_operator']['id'],))
        assert db.execute('select count(*) from public.matches').fetchone()[0]==146
        assert db.execute('select count(*) from public.match_events').fetchone()[0]==0
    descriptor=os.open(credentials,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(descriptor,'w') as stream:
        json.dump({'db':f'postgresql://{login}:{password}@127.0.0.1:55432/{NAME}','accounts':accounts},stream)
    print('Demostración local creada con 146 partidos, seis cuentas de ensayo y cero eventos.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('settings',type=Path,help='Archivo privado de Docker Compose local')
    parser.add_argument('base',type=Path,help='SQL de reconstrucción producido por generar.py ensayo')
    parser.add_argument('credentials',type=Path,help='Archivo privado fuera del repositorio')
    args=parser.parse_args()
    prepare(args.settings,args.base,args.credentials)
