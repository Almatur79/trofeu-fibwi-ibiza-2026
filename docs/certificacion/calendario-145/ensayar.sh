#!/usr/bin/env bash
# Requires PostgreSQL binaries (initdb and pg_ctl) and the project's Python dependencies.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
cluster=$(mktemp -d)
trap 'pg_ctl -D "$cluster/data" -w stop >/dev/null 2>&1 || true; rm -rf -- "$cluster"' EXIT
initdb -D "$cluster/data" -U postgres -A trust >"$cluster/init.log"
pg_ctl -D "$cluster/data" -l "$cluster/server.log" -o "-h 127.0.0.1 -p 55439 -k $cluster" -w start
export PGHOST=127.0.0.1 PGPORT=55439 PGUSER=postgres
database=trofeu_cert_calendario_oficial_local
createdb "$database"
psql -v ON_ERROR_STOP=1 -d "$database" <<'SQL'
create role anon;
create role authenticated;
create role service_role;
create schema auth;
create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql stable as $$
 select nullif(current_setting('request.jwt.claim.sub', true),'')::uuid
$$;
SQL
psql -v ON_ERROR_STOP=1 -d "$database" -f planificador/preproduccion/render/semilla-plantilla.sql >"$cluster/seed.log"
psql -v ON_ERROR_STOP=1 -d "$database" -f fixes/team_kits_schema.sql >"$cluster/kits.log"
createdb -T "$database" trofeu_cert_nueve_campos_panel
python docs/certificacion/calendario-145/simular_145.py
python docs/certificacion/calendario-145/ensayar_migracion.py
python - <<'PY'
import sys
sys.path.insert(0,'tests')
import nueve_campos as nine
nine.LOCAL_PREFIX=nine.LOCAL_PREFIX.replace(':55432',':55439')
nine.run('trofeu_cert_nueve_campos_panel',True)
PY
