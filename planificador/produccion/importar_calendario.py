"""Validate the director's workbook and stage it as a new, recoverable draft."""

import argparse
from datetime import date, datetime, time
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'fiabilidad')]
from modelo import MATCHES, VENUES, conflict_report, parse_slot, schedule
from exportar import assess
from verificar import agenda
from oraculo import schedule_errors
from generar_emergencia import run as emergency
from servidor import EDITORS, connect

COLUMNS = ('Fecha', 'Inicio', 'Instalación', 'Campo', 'ID')


def read_workbook(raw):
    with BytesIO(raw) as stream:
        workbook = load_workbook(stream, read_only=True, data_only=False)
        try:
            rows = iter(workbook['Calendario general'].values)
            headers = next(rows, ())
            if any(headers.count(name) != 1 for name in COLUMNS):
                raise ValueError(f'La hoja necesita las columnas {", ".join(COLUMNS)}.')
            columns = [headers.index(name) for name in COLUMNS]
            venues = {name: key for key, name in VENUES.items()}
            book = {}
            for line, row in enumerate(rows, 2):
                if not any(value is not None for value in row):
                    continue
                try:
                    day, kickoff, venue, pitch, mid = (row[i] for i in columns)
                    if isinstance(day, date):
                        if (day.year, day.month) != (2026, 12):
                            raise ValueError('Fecha ajena al torneo.')
                        day = day.day
                    if type(day) is not int or day not in (27, 28, 29):
                        raise ValueError('Fecha inválida.')
                    if isinstance(kickoff, str):
                        kickoff = datetime.strptime(kickoff, '%H:%M').time()
                    if not isinstance(kickoff, time) or kickoff.second or kickoff.microsecond:
                        raise ValueError('Hora inválida. Usa HH:MM.')
                    if mid in book or mid not in MATCHES:
                        raise ValueError('ID de partido desconocido o repetido.')
                    if type(pitch) not in (int, str):
                        raise ValueError('Campo inválido.')
                    start = (day - 27) * 1440 + kickoff.hour * 60 + kickoff.minute
                    book[mid] = parse_slot(mid, start, venues[venue], 0 if pitch == 'F11' else int(pitch))
                except (IndexError, KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f'Fila {line} inválida: {exc}') from exc
        finally:
            workbook.close()
    if book.keys() != MATCHES.keys():
        raise ValueError(f'Faltan partidos: {", ".join(sorted(MATCHES.keys() - book.keys()))}.')
    return book


def validate(book):
    issues = sorted({row['code'] for row in conflict_report(book, []) if row['severity'] == 'error'}
                    | schedule_errors(book))
    if issues:
        raise ValueError(f'Conflictos deportivos: {", ".join(issues)}.')
    try:
        context, *_ = assess(schedule(book))
    except AssertionError as exc:
        raise ValueError('Incumplimiento adicional en la verificación de agenda, rotación o clausura.') from exc
    return agenda(schedule(book), context)


def stage(dsn, book, revision, actor, digest, *, hosted=False, authorization=None):
    url = urlsplit(dsn)
    local = url.hostname == '127.0.0.1' and url.port == 55432 and url.path.startswith('/trofeu_cert_')
    if hosted:
        query = parse_qs(url.query)
        if not (url.hostname and url.hostname.endswith('.supabase.co')
                and query.get('sslmode') == ['verify-full'] and len(query.get('sslrootcert', [])) == 1):
            raise ValueError('La preparación alojada exige Supabase y PostgreSQL con TLS y CA verificados.')
    if url.scheme not in ('postgres', 'postgresql') or (not hosted and not local):
        raise ValueError('La escritura local exige una base trofeu_cert_* en el puerto 55432.')
    with connect(dsn) as db:
        db.execute('begin immediate')
        row = db.execute('select revision,draft from workspace where id=1').fetchone()
        if row['revision'] != revision:
            raise ValueError('La revisión del borrador ha cambiado.')
        roles = {r['role'] for r in db.execute('select role from public.user_roles where user_id=?', (actor,))}
        if not roles.intersection(EDITORS):
            raise ValueError('Se requiere una cuenta de dirección vigente.')
        old = json.loads(row['draft'])
        fixed = {r['id'] for r in db.execute(
            "select id from public.matches where status is distinct from 'scheduled' or home_score is not null or away_score is not null")}
        inventory = {r['id'] for r in db.execute('select id from public.matches')}
        if inventory != book.keys() or inventory != old['book'].keys():
            raise ValueError('El inventario deportivo del destino difiere del Excel o del borrador.')
        if any(book[mid] != old['book'][mid] for mid in fixed | set(old['locks'])):
            raise ValueError('El calendario cambia un partido bloqueado o con actividad deportiva.')
        if any(item['severity'] == 'error' for item in conflict_report(book, old['closures'])):
            raise ValueError('El calendario incumple las restricciones del borrador vigente.')
        if book == old['book']:
            return revision
        new = {**old, 'book': book}
        db.execute('update workspace set revision=?,draft=? where id=1', (revision+1, json.dumps(new)))
        db.execute('insert into history(revision,actor,action,undo_state) values (?,?,?,?)',
                   (revision+1, str(actor), 'Importar borrador · SHA-256 '+digest+(f' · {authorization}' if authorization else ''), row['draft']))
    return revision+1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('output', type=Path, help='Nueva carpeta para calendario verificado y paquete de emergencia')
    destinations = parser.add_mutually_exclusive_group()
    destinations.add_argument('--stage-local', type=Path, help='JSON privado con la conexión db de la copia local')
    destinations.add_argument('--stage-authorized', type=Path, help='JSON privado de Supabase para uso tras autorización expresa')
    parser.add_argument('--authorization', help='Referencia de la autorización expresa de Dirección')
    parser.add_argument('--revision', type=int)
    parser.add_argument('--actor', type=UUID)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error('Elige una carpeta nueva con directorio padre existente.')
    raw = args.workbook.read_bytes()
    digest = sha256(raw).hexdigest()
    destination = args.stage_local or args.stage_authorized
    if args.stage_authorized and not (args.authorization or '').strip():
        parser.error('La operación alojada requiere referencia de autorización expresa de Dirección.')
    if args.authorization and not args.stage_authorized:
        parser.error('La referencia de autorización se usa en la operación alojada.')
    if destination and (args.actor is None or args.revision is None or args.approved_sha256 != digest):
        parser.error('Para sustituir el borrador local indica actor, revisión y SHA-256 aprobado del Excel.')
    if not destination and any(value is not None for value in (args.actor, args.revision, args.approved_sha256)):
        parser.error('Los datos de autorización solo se usan junto con --stage-local.')
    book = read_workbook(raw)
    calendar = validate(book)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        prepared = Path(temp) / 'entrega'
        emergency(prepared, calendar=calendar, source_sha256=digest)
        (prepared/'Calendario-validado.json').write_text(json.dumps(schedule(book), ensure_ascii=False, indent=2)+'\n')
        prepared.rename(args.output)
    print(json.dumps({'excel_sha256': digest, 'partidos': len(book), 'salida': str(args.output)}, ensure_ascii=False))
    if destination:
        revision = stage(json.loads(destination.read_text())['db'], book, args.revision, args.actor, digest,
                         hosted=bool(args.stage_authorized), authorization=args.authorization)
        print(f'Borrador en revisión {revision}.')


if __name__ == '__main__':
    main()
