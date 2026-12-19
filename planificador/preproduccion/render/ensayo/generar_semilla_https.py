"""Generate disposable Supabase SQL without embedding any live credentials."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REF = 'pewfuuirqfvcxmjezmtr'


def literal(value):
    return "'" + value.replace("'", "''") + "'"


def main():
    inventory = json.loads((ROOT/'docs/certificacion/calendario-145/inventario.json').read_text())
    matches = inventory['partidos']
    teams = [{**item,'name':'Equipo de ensayo '+item['id'].upper()} for item in inventory['equipos']]
    lanes = sorted({m['pitch_id'] for m in matches})
    assert len(teams)==53 and len(matches)==145 and len(lanes)==9
    seed = (ROOT/'planificador/preproduccion/render/semilla-plantilla.sql').read_text()
    assert seed.rstrip().endswith('commit;')
    print(seed.rstrip().removesuffix('commit;').replace('abcdefghijklmnopqrst', REF))
    print("""
insert into public.pitches(id,venue_id,name,formats) values
 ('kiko1','kiko','Kiko Serra 1','{7,8}'),('kiko2','kiko','Kiko Serra 2','{7,8}');
delete from public.matches;
delete from public.teams;
update trofeu_private.workspace set published=draft where id=1;
""")
    for table, rows in [('teams',teams),('matches',matches)]:
        keys = ','.join(rows[0])
        data = literal(json.dumps(rows,ensure_ascii=False))
        print(f'insert into public.{table} ({keys}) select {keys} from jsonb_populate_recordset(null::public.{table},{data}::jsonb);')
    print((ROOT/'fixes/audiencia_persistente.sql').read_text().strip()
          .removeprefix('-- Additive, private and separate from competition data.\nbegin;')
          .removesuffix('commit;').replace('xlazediodcplxnkusakb',REF))
    print("""
revoke all on all tables in schema public from public, anon, authenticated;
revoke execute on all functions in schema public from public, anon, authenticated;
alter role trofeu_preprod login password 'FIXTURE_DB_PASSWORD_REPLACE';
insert into auth.users(instance_id,id,aud,role,email,encrypted_password,email_confirmed_at,
 raw_app_meta_data,raw_user_meta_data,created_at,updated_at,confirmation_token,email_change,recovery_token,email_change_token_new)
select '00000000-0000-0000-0000-000000000000',gen_random_uuid(),'authenticated','authenticated',
 'campo-' || lpad(i::text,2,'0') || '@fixture.example',
 extensions.crypt('FIXTURE_AUTH_PASSWORD_REPLACE',extensions.gen_salt('bf')),now(),
 '{"provider":"email","providers":["email"]}','{}',now(),now(),'','','',''
from generate_series(1,11) i;
insert into public.user_roles(user_id,role)
select id,case when split_part(email,'@',1) in ('campo-10','campo-11') then 'admin' else 'field_operator' end
from auth.users where email like 'campo-%@fixture.example';
""")
    for index,lane in enumerate(lanes,1):
        print(f"""insert into public.field_assignments(user_id,pitch_id)
select id,{literal(lane)} from auth.users where email='campo-{index:02d}@fixture.example';""")
    print("""
commit;
select (select count(*) from public.matches) as matches,
       (select count(*) from public.teams) as teams,
       (select count(*) from public.field_assignments) as assignments,
       (select count(*) from public.user_roles) as roles;
""")


if __name__ == '__main__':
    main()
