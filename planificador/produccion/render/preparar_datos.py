"""Plan or execute an insert-only transfer through two authenticated TLS connections."""
import argparse
import os
import sys
from urllib.parse import parse_qs, urlsplit

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

SOURCE = 'xlazediodcplxnkusakb'
TARGET = 'jhuxoubelvwdeipqahry'
CORE = ('public.teams','public.matches','public.team_kits','trofeu_private.team_crests')
ROSTERS = ('public.players','public.coaches')
KEY = {'public.team_kits':'team_id','trofeu_private.team_crests':'team_id'}


def dsn_guard(dsn, ref):
    parsed=urlsplit(dsn)
    host=parsed.hostname or ''
    pool=host.endswith('.pooler.supabase.com') and (parsed.username or '').endswith('.'+ref)
    if (parsed.scheme not in ('postgresql','postgres') or not (pool or host==f'db.{ref}.supabase.co')
            or parse_qs(parsed.query).get('sslmode')!=['verify-full']):
        raise ValueError('Destino o TLS incorrecto')


def rows(db, table):
    key=KEY.get(table,'id')
    return {r['key']:r['value'] for r in db.execute(sql.SQL('select {}::text key,to_jsonb(t) value from {} t')
        .format(sql.Identifier(key),sql.Identifier(*table.split('.'))))}


def check_identity(db, table, ref):
    row=db.execute(sql.SQL('select project_ref from {} where id=1')
                   .format(sql.Identifier('trofeu_private',table))).fetchone()
    if not row or row['project_ref']!=ref:
        raise ValueError('Identidad del proyecto incorrecta')


def transfer(source, target, rosters_only=False, apply=False):
    for db in (source,target):
        db.execute('set transaction isolation level repeatable read')
        db.execute("set local lock_timeout='3s'")
    source.execute('set transaction read only')
    if not apply:
        target.execute('set transaction read only')
    check_identity(source,'preprod_identity',SOURCE)
    check_identity(target,'production_identity',TARGET)
    tables=ROSTERS if rosters_only else CORE+ROSTERS
    # Foreign keys and unique constraints remain enabled. Refuse concurrent updates.
    if apply:
        target.execute(sql.SQL('lock table {} in share row exclusive mode').format(
            sql.SQL(',').join(sql.Identifier(*table.split('.')) for table in sorted(tables))))
    if not rosters_only:
        for db in (source,target):
            if db.execute("""select exists(select 1 from public.matches
              where status<>'scheduled' or home_score is not null or away_score is not null)
              or exists(select 1 from public.match_events) active""").fetchone()['active']:
                raise ValueError('La transferencia inicial exige origen y destino sin actividad deportiva')
    batches={}
    for table in tables:
        expected,current=rows(source,table),rows(target,table)
        def comparable(row):
            return {k:v for k,v in row.items() if not (table in ROSTERS and k=='published')}
        differences=sum(comparable(row)!=comparable(current[key]) for key,row in expected.items() if key in current)
        extras=len(current.keys()-expected.keys())
        if differences or (table in CORE and extras):
            raise ValueError(f'Conflicto en {table}: {differences} diferentes y {extras} exclusivos de destino')
        insert=[row for key,row in expected.items() if key not in current]
        if table in ROSTERS:
            identity=(lambda r:(r['team_id'],r['shirt_number'])) if table=='public.players' else (
                lambda r:(r['team_id'],r['full_name'].strip().lower(),r['role'].strip().lower()))
            occupied={identity(row) for row in current.values()}
            if any(identity(row) in occupied for row in insert):
                raise ValueError(f'Identidad deportiva duplicada en {table}')
            insert=[dict(row,published=False) for row in insert]
        batches[table]=insert
    if apply:
        for table,values in batches.items():
            ident=sql.Identifier(*table.split('.'))
            for row in values:
                target.execute(sql.SQL('insert into {} select * from jsonb_populate_record(null::{}, %s)')
                               .format(ident,ident),(Jsonb(row),))
    return {table:len(values) for table,values in batches.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rosters-only',action='store_true')
    parser.add_argument('--apply',choices=[TARGET],help='Requires explicit production authorization')
    args=parser.parse_args()
    try:
        src=os.environ['TROFEU_TRANSFER_SOURCE']
        dst=os.environ['TROFEU_TRANSFER_TARGET']
        dsn_guard(src,SOURCE)
        dsn_guard(dst,TARGET)
        with psycopg.connect(src,row_factory=dict_row,connect_timeout=5) as source, psycopg.connect(
                dst,row_factory=dict_row,connect_timeout=5) as target:
            totals=transfer(source,target,args.rosters_only,bool(args.apply))
        print(('Aplicado ' if args.apply else 'Plan de solo lectura ')+str(totals))
    except ValueError as exc:
        sys.exit(str(exc))
    except (KeyError,psycopg.Error) as exc:
        sys.exit('Transferencia interrumpida: '+type(exc).__name__)


if __name__=='__main__':
    main()
