"""Generate role-binding SQL for one approved GitHub run. No network access."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    args = parser.parse_args()
    if not re.fullmatch('[0-9]{1,20}',args.run_id):
        parser.error('Identificador de ejecución inválido')
    dotacion = json.loads((ROOT/'docs/certificacion/puesta-en-marcha-privada/dotacion.json').read_text())
    slots = [('field_operator',p['pitch_id']) for p in dotacion['operadores']] + [('admin',None)]*2
    assert len(slots)==11 and len({p for role,p in slots if role=='field_operator'})==9
    values = []
    for i,(role,pitch) in enumerate(slots,1):
        assert pitch is None or re.fullmatch('[a-z0-9-]+',pitch)
        field = f"'{pitch}'" if pitch else 'NULL::text'
        values.append(f"('prueba-{args.run_id}-{i}@trofeu.example.invalid','{role}',{field})")
    script = (ROOT/'planificador/preproduccion/certificacion/asignar_cuentas.psql').read_text()
    original = """CREATE TEMP TABLE operational_accounts ON COMMIT DROP AS
SELECT * FROM jsonb_to_recordset(:'accounts'::jsonb) AS a(user_id uuid,role text,pitch_id text);"""
    assert script.count(original)==1
    replacement = """CREATE TEMP TABLE operational_accounts ON COMMIT DROP AS
SELECT u.id AS user_id,x.role,x.pitch_id FROM (VALUES
"""+',\n'.join(values)+"""
) AS x(email,role,pitch_id) JOIN auth.users u ON lower(u.email)=x.email AND u.email_confirmed_at IS NOT NULL;"""
    print(script.replace('\\set ON_ERROR_STOP on\n','').replace(original,replacement))


if __name__=='__main__':
    main()
