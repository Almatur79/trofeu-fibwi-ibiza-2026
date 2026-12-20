#!/usr/bin/env bash
# Requires PostgreSQL binaries (initdb and pg_ctl) and the project's Python dependencies.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
cluster=$(mktemp -d)
trap 'pg_ctl -D "$cluster/data" -w stop >/dev/null 2>&1 || true; rm -rf -- "$cluster"' EXIT
initdb -D "$cluster/data" -U postgres -A trust --encoding=UTF8 --locale=C >"$cluster/init.log"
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
if [[ ${TROFEU_CERT_CACHE:-} == 1 ]]; then
    python docs/certificacion/operativa-final/ensayar_cache.py
    exit
fi
psql -v ON_ERROR_STOP=1 -d "$database" -f fixes/team_kits_schema.sql >"$cluster/kits.log"
createdb -T "$database" trofeu_cert_nueve_campos_panel
if [[ ${TROFEU_CERT_CARGA_SOSTENIDA:-} != 1 ]]; then
    if [[ ${TROFEU_CERT_PREMIOS:-} == 1 ]]; then
        psql -v ON_ERROR_STOP=1 -d "$database" -c "update trofeu_private.preprod_identity set project_ref='xlazediodcplxnkusakb'" >/dev/null
        psql -v ON_ERROR_STOP=1 -d "$database" -f fixes/premios_individuales.sql >/dev/null
        psql -v ON_ERROR_STOP=1 -d "$database" -c "update trofeu_private.preprod_identity set project_ref='abcdefghijklmnopqrst'" >/dev/null
    fi
    python docs/certificacion/calendario-145/simular_145.py
    if [[ ${TROFEU_CERT_MASIVA:-0} != 0 ]]; then exit; fi
    if [[ ${TROFEU_CERT_COPIA_PREMIOS:-} == 1 ]]; then exit; fi
    python docs/certificacion/calendario-145/ensayar_migracion.py
fi
python - <<'PY'
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,'tests')
import nueve_campos as nine
nine.LOCAL_PREFIX=nine.LOCAL_PREFIX.replace(':55432',':55439')
official=(json.loads(Path('docs/certificacion/calendario-145/inventario.json').read_text())
          if os.environ.get('TROFEU_CERT_OPERATIVA')=='1' else None)
if official:
    import subprocess
    subprocess.run(['createdb','-T','trofeu_cert_nueve_campos_panel','trofeu_cert_nueve_campos_pasarela'],check=True)
    gateway=os.environ.pop('TROFEU_CERT_PASARELA',None)
    if os.environ.get('TROFEU_CERT_CARGA_SOSTENIDA')!='1':
        nine.run('trofeu_cert_nueve_campos_panel',True,official)
    if gateway:
        # runuser can lower the soft limit to 1024 even when the hard limit
        # can accommodate every socket in this loopback-only experiment.
        import resource
        soft,hard=resource.getrlimit(resource.RLIMIT_NOFILE)
        target=8192 if hard==resource.RLIM_INFINITY else min(8192,hard)
        if soft!=resource.RLIM_INFINITY and soft<target:
            resource.setrlimit(resource.RLIMIT_NOFILE,(target,hard))
        os.environ['TROFEU_CERT_PASARELA']=gateway
        nine.run('trofeu_cert_nueve_campos_pasarela',True,official)
else:
    nine.run('trofeu_cert_nueve_campos_panel',True)
PY
if [[ ${TROFEU_CERT_OPERATIVA:-} == 1 ]]; then
    source_db=trofeu_cert_nueve_campos_panel
    if [[ ${TROFEU_CERT_CARGA_SOSTENIDA:-} == 1 ]]; then source_db=trofeu_cert_nueve_campos_pasarela; fi
    restored_db=trofeu_cert_recuperacion_operativa
    pg_dump --format=custom "$source_db" > "$cluster/recovery.dump"
    createdb "$restored_db"
    pg_restore --exit-on-error --dbname="$restored_db" "$cluster/recovery.dump"
    for table in public.matches public.teams public.match_events public.group_qualifications \
                 public.field_assignments public.user_roles auth.users trofeu_private.scores \
                 trofeu_private.history trofeu_private.corrections trofeu_private.incidents \
                 trofeu_private.official trofeu_private.workspace; do
        fingerprint="select count(*),md5(string_agg(to_jsonb(t)::text,'|' order by to_jsonb(t)::text)) from $table t"
        original=$(psql -At -v ON_ERROR_STOP=1 -d "$source_db" -c "$fingerprint")
        restored=$(psql -At -v ON_ERROR_STOP=1 -d "$restored_db" -c "$fingerprint")
        [[ "$original" == "$restored" ]]
    done
    printf '%s\n' 'Restauración local: 13 tablas cotejadas por recuento y huella, incluidos inventario, actas, correcciones y roles.'
fi
