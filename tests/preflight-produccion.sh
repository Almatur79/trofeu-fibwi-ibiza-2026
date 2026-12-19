#!/usr/bin/env bash
# Run only inside a container with --network none.
set -euo pipefail
pg=$(find /usr/lib/postgresql -name pg_ctl | sort -V | tail -1)
PATH="$(dirname "$pg"):$PATH"
scratch=$(mktemp -d)
chown ensayo "$scratch"
runuser -u ensayo -- initdb -D "$scratch/pg" -U postgres -A trust >/dev/null
runuser -u ensayo -- pg_ctl -D "$scratch/pg" -l "$scratch/log" -o "-h 127.0.0.1 -p 55439 -k $scratch" -w start >/dev/null
export PGHOST=127.0.0.1 PGPORT=55439 PGUSER=postgres
psql -v ON_ERROR_STOP=1 -c 'create role anon; create role authenticated; create role service_role; create role trofeu_worker;' >/dev/null
for name in fixture_source fixture_target; do
    createdb "$name"
    psql -v ON_ERROR_STOP=1 -d "$name" <<'SQL' >/dev/null
create schema trofeu_private;
create table trofeu_private.preprod_identity(id int, project_ref text);
create table public.players(id uuid primary key,team_id text, full_name text, shirt_number int, published bool, unique(team_id,shirt_number));
create table public.coaches(id uuid primary key,team_id text,full_name text,role text,published bool);
create table public.teams(id text primary key,name text);
create table public.matches(id text primary key,status text,home_score int,away_score int, team_id text references public.teams);
create table public.match_events(id text primary key);
create table public.team_kits(team_id text primary key references public.teams, home_kit_url text);
create table trofeu_private.team_crests(team_id text primary key references public.teams, image bytea);
SQL
done
psql -v ON_ERROR_STOP=1 -d fixture_source <<'SQL' >/dev/null
insert into trofeu_private.preprod_identity values(1,'xlazediodcplxnkusakb');
insert into public.teams values ('a','Ficticio');
insert into public.matches values ('fixture','scheduled',null,null,'a');
insert into public.team_kits values ('a','https://fixture.invalid/kit');
insert into trofeu_private.team_crests values ('a',decode('1234','hex'));
insert into public.players values ('00000000-0000-0000-0000-000000000001','a','Ficticio',9,true);
insert into public.coaches values ('00000000-0000-0000-0000-000000000002','a','Ficticio','técnico',true);
SQL
if psql -v ON_ERROR_STOP=1 -d fixture_source -f planificador/produccion/render/identidad.sql >/dev/null 2>&1; then
    echo 'La identidad de producción debe rechazar preproducción' >&2
    exit 1
fi
psql -v ON_ERROR_STOP=1 -d fixture_target -c 'drop table trofeu_private.preprod_identity' >/dev/null
psql -v ON_ERROR_STOP=1 -d fixture_target -f planificador/produccion/render/identidad.sql >/dev/null
psql -v ON_ERROR_STOP=1 -d fixture_target -f planificador/produccion/render/diferencias.sql >/dev/null
TEST_SOURCE=postgresql://postgres@127.0.0.1:55439/fixture_source TEST_TARGET=postgresql://postgres@127.0.0.1:55439/fixture_target python tests/preflight-produccion.py
