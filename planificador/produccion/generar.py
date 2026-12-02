"""Generate the approved schedule SQL and a schema-only local fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from modelo import BASE, MATCHES, TEAMS, conflict_report, rest_rows

KEYS = ('category_id','phase','group_name','home_team_id','away_team_id','home_source','away_source')
MIXED = {'putxet','rafel','josep'}


def quote(value):
    if value is None:
        return 'NULL'
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, list):
        return f"array[{','.join(map(quote,value))}]"
    if isinstance(value, int):
        return str(value)
    return "'" + value.replace("'", "''") + "'"


def insert(table, rows):
    fields = list(rows[0])
    data = ',\n'.join('('+','.join(quote(row[k]) for k in fields)+')' for row in rows)
    return f"insert into {table} ({','.join(fields)}) values\n{data};\n"


def approved(catalog):
    if any(row['severity']=='error' for row in conflict_report(BASE['partidos'],[])):
        raise ValueError('El candidato incumple restricciones deportivas.')
    snapshot = {row['id']: row['body'] for row in catalog['fixtures'] if row['kind']=='match'}
    assert len(snapshot)==len(MATCHES)==146 and snapshot.keys()==MATCHES.keys()
    assert {t['id']: (t['name'],t['category_id'],t['group_name']) for t in catalog['teams']} == {
        i:(t['name'],t['category_id'],t['group_name']) for i,t in TEAMS.items()}
    for mid, m in MATCHES.items():
        assert all(m[key]==snapshot[mid][key] for key in KEYS),mid
    def pitch_id(value):
        site,pitch=value.split('-')
        if site=='canto' or (pitch=='0' and site in MIXED):
            return value
        return site if pitch=='0' else site+pitch
    matches = [
        dict(id=row['id'], **{k:row[k] for k in KEYS},
             prior_kickoff=snapshot[row['id']]['kickoff_at'],prior_pitch=snapshot[row['id']]['pitch_id'],
             prior_venue=snapshot[row['id']]['venue'],kickoff_at=row['kickoff_at'],
             pitch_id=pitch_id(row['pitch_id']),venue=row['venue'])
        for row in rest_rows('matches',BASE['partidos'])
    ]
    existing = {row['id'] for row in catalog['fixtures'] if row['kind']=='pitch'}
    added = [dict(p,id=pitch_id(p['id'])) for p in rest_rows('pitches',None) if pitch_id(p['id']) not in existing]
    assert len(matches)==146 and len(added)==6 and len(existing)==8
    venue = dict(id='canto',name='Can Cantó',address='Carrer des Cubells 12, Eivissa',
                 maps_url='https://www.google.com/maps/search/?api=1&query=Can+Cant%C3%B3+Eivissa')
    digest=hashlib.sha256(json.dumps(BASE['partidos'],sort_keys=True).encode()).hexdigest()
    rows=insert('trofeu_release.candidate',matches)
    rows+=insert('expected_teams',catalog['teams'])
    rows+=insert('public.venues',[venue])+insert('public.pitches',added)
    return (HERE/'publicar.sql.in').read_text().replace('-- CANDIDATE_DATA',rows).replace('CANDIDATE_SHA256',digest)


def fixture(catalog):
    meta=json.loads((HERE/'inventario-alojado.json').read_text())
    lines=["create schema auth;", "create table auth.users(id uuid primary key);",
           "create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;",
           "grant usage on schema auth to anon,authenticated;",
           "create schema if not exists graphql_public;"]
    for row in meta['relations']:
        name=row['relname']
        definitions=[]
        for c in (c for c in meta['columns'] if c['table_name']==name):
            data_type='integer[]' if c['data_type']=='ARRAY' else c['data_type']
            default=f" default {c['column_default']}" if c['column_default'] is not None else ''
            null=' not null' if c['is_nullable']=='NO' else ''
            definitions.append(f"{c['column_name']} {data_type}{default}{null}")
        lines.append(f"create table public.{name} ({','.join(definitions)});")
        if row['relrowsecurity']:
            lines.append(f"alter table public.{name} enable row level security;")
    constraints=meta['constraints']
    for c in sorted(constraints,key=lambda c:c['definition'].startswith('FOREIGN KEY')):
        lines.append(f"alter table public.{c['relation']} add constraint {c['conname']} {c['definition']};")
    names={c['conname'] for c in constraints}
    lines.extend(i['indexdef']+';' for i in meta['indexes'] if i['indexname'] not in names)
    lines += ['set check_function_bodies=off;']
    for rpc in meta['rpcs']:
        lines.append(rpc['definition'].strip()+';')
        if rpc['proacl']:
            signature=f"public.{rpc['proname']}({rpc['args']})"
            lines.append(f"revoke all on function {signature} from public,anon,authenticated;")
            if 'authenticated=X/' in rpc['proacl']:
                lines.append(f'grant execute on function {signature} to authenticated;')
    for p in meta['policies']:
        using=f" using ({p['qual']})" if p['qual'] else ''
        check=f" with check ({p['with_check']})" if p['with_check'] else ''
        lines.append(f"create policy {p['policyname']} on public.{p['tablename']} for {p['cmd']} "
                     f"to {p['roles'][1:-1]}{using}{check};")
    for g in meta['grants']:
        lines.append(f"grant {g['privilege_type']} on public.{g['table_name']} to {g['grantee']};")
    lines += [t['definition']+';' for t in meta['extra']]
    lines.append(insert('public.categories',rest_rows('categories',None)))
    lines.append(insert('public.teams',catalog['teams']))
    for kind, table in [('venue','venues'),('pitch','pitches'),('match','matches')]:
        lines.append(insert('public.'+table,[r['body'] for r in catalog['fixtures'] if r['kind']==kind]))
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('publicar','ensayo'))
    args=parser.parse_args()
    catalog=json.loads((HERE/'catalogo-alojado.json').read_text())
    print((approved if args.mode=='publicar' else fixture)(catalog),end='')


if __name__=='__main__':
    main()
