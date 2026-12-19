#!/usr/bin/env bash
set -eu
d=$(mktemp -d)
chown ensayo "$d"
pg=$(find /usr/lib/postgresql -name pg_ctl | sort -V | tail -1)
PATH="$(dirname "$pg"):$PATH"
runuser -u ensayo -- initdb -D "$d/data" -U postgres -A trust --encoding=UTF8 --locale=C >/dev/null
runuser -u ensayo -- pg_ctl -D "$d/data" -l "$d/log" -o "-h 127.0.0.1 -p 55439 -k $d" -w start >/dev/null
export PGHOST=127.0.0.1 PGPORT=55439 PGUSER=postgres
createdb premios_test
psql -v ON_ERROR_STOP=1 -d premios_test <<'SQL'
create role anon;
create role authenticated;
create role service_role;
create role trofeu_worker login;
create schema trofeu_private;
create table trofeu_private.preprod_identity(id int, project_ref text);
insert into trofeu_private.preprod_identity values(1,'xlazediodcplxnkusakb');
create table trofeu_private.workspace(id int primary key);
insert into trofeu_private.workspace values(1);
grant usage on schema trofeu_private to trofeu_worker;
grant select on trofeu_private.workspace to trofeu_worker;
SQL
psql -v ON_ERROR_STOP=1 -d premios_test <<'SQL'
create table public.teams(id text primary key,name text,category_id text);
create table public.players(id uuid primary key,team_id text,shirt_number int,full_name text);
create table public.matches(id text primary key,category_id text,home_team_id text,away_team_id text,status text,pitch_id text,venue text,kickoff_at timestamptz);
create table public.user_roles(user_id uuid,role text);
create table public.field_assignments(user_id uuid,pitch_id text);
grant select on all tables in schema public to trofeu_worker;
grant update(status) on public.matches to trofeu_worker;
insert into public.teams values ('a','A','u9'),('b','B','u9'),('c','C','u9'),('d','D','u10');
insert into public.players values
 ('00000000-0000-0000-0000-000000000001','a',1,'Álex ficticio'),
 ('00000000-0000-0000-0000-000000000002','b',2,'Bruno ficticio'),
 ('00000000-0000-0000-0000-000000000003','b',3,'César ficticio'),
 ('00000000-0000-0000-0000-000000000004','c',4,'Dani ficticio'),
 ('00000000-0000-0000-0000-000000000005','d',5,'Eli ficticio');
insert into public.matches values
 ('one','u9','a','b','finished','kiko1','Campo 1','2026-12-27 12:00+01'),
 ('two','u9','a','b','finished','kiko1','Campo 1','2026-12-28 12:00+01'),
 ('other','u9','a','b','finished','kiko2','Campo 2','2026-12-29 12:00+01'),
 ('scheduled','u9','a','b','scheduled','kiko1','Campo 1',null),
 ('cancelled','u9','a','b','cancelled','kiko1','Campo 1',null);
insert into public.user_roles values ('00000000-0000-0000-0000-00000000000a','field_operator'),('00000000-0000-0000-0000-00000000000b','admin'),('00000000-0000-0000-0000-00000000000c','communication'),('00000000-0000-0000-0000-00000000000d','competition'),('00000000-0000-0000-0000-00000000000e','superadmin'),('00000000-0000-0000-0000-00000000000f','advertising');
insert into public.field_assignments values ('00000000-0000-0000-0000-00000000000a','kiko1');
SQL
psql -v ON_ERROR_STOP=1 -d premios_test -f fixes/premios_individuales.sql >/dev/null
TROFEU_TEST_AWARDS_DSN=postgresql://postgres@127.0.0.1:55439/premios_test PYTHONPATH=planificador python tests/premios_pg.py -v
