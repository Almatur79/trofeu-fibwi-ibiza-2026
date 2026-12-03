"""Generate SQL for a fresh hosted rehearsal, preserving managed Supabase Auth."""

import argparse
import json
from pathlib import Path
import re
import sys

PRODUCTION = 'jhuxoubelvwdeipqahry'
PRODUCTION_DIR = Path(__file__).resolve().parents[2]/'produccion'
sys.path.insert(0,str(PRODUCTION_DIR))
from generar import fixture


def seed(ref):
    if not re.fullmatch('[a-z0-9]{20}',ref) or ref==PRODUCTION:
        raise ValueError('Introduce la referencia nueva del proyecto de pruebas.')
    catalogue=json.loads((PRODUCTION_DIR/'catalogo-alojado.json').read_text())
    for item in catalogue['fixtures']:
        if item['kind']=='match':
            item['body'].update(kickoff_at=None,pitch_id=None,venue=None)
    schema=fixture(catalogue).split('create table public.user_roles',1)[1]
    migrations=[]
    for name in ('reducir_privilegios','integrar_operacion','auditar_cambios'):
        migration,=(PRODUCTION_DIR/'migraciones').glob(f'*{name}*')
        migrations.append(re.sub(r'(?im)^(begin|commit);[ \t]*$', '', migration.read_text()))
    return '\n'.join([
        f'-- SOLO proyecto nuevo de pruebas: {ref}',
        """begin;
do $$ begin
  if to_regclass('public.matches') is not null or to_regnamespace('trofeu_private') is not null then
    raise exception 'La semilla exige un proyecto nuevo sin tablas del torneo.';
  end if;
end $$;""",
        'create table public.user_roles'+schema,
        *migrations,
        f"""create role trofeu_preprod nologin;
grant trofeu_worker to trofeu_preprod;
create table trofeu_private.preprod_identity(
    id integer primary key check(id=1),
    project_ref text not null check(project_ref <> '{PRODUCTION}')
);
revoke all on trofeu_private.preprod_identity from public,anon,authenticated;
grant select on trofeu_private.preprod_identity to trofeu_worker;
insert into trofeu_private.preprod_identity values(1,'{ref}');
update public.teams set name='Equipo de ensayo ' || upper(id),crest_url=null,photo_url=null;
update trofeu_private.catalog
   set payload=(payload::jsonb || jsonb_build_object('name','Equipo de ensayo ' || upper(id),
                                                   'crest_url',null,'photo_url',null))::text
 where kind='teams';
commit;""",
    ])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_ref')
    args=parser.parse_args()
    print(seed(args.project_ref))
