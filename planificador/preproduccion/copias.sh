#!/usr/bin/env bash
set -euo pipefail
umask 077
DB_CONTAINER=trofeu-preprod-db-1

case "${1:-}" in
  backup)
    if [[ $# != 2 || -e "$2" ]]; then
      echo 'Uso: copias.sh backup archivo-nuevo.dump' >&2
      exit 2
    fi
    set -o noclobber
    if ! docker exec "$DB_CONTAINER" sh -ec '
      PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U supabase_admin -d postgres \
        --format=custom --schema=trofeu_private --schema=auth' >"$2"; then
      echo 'Falló la copia. El archivo puede estar incompleto.' >&2
      exit 1
    fi
    sha256sum -- "$2"
    ;;
  verify)
    if [[ $# != 3 || ! -s "$2" || ! "$3" =~ ^trofeu_restore_[a-z0-9_]{1,25}$ ]]; then
      echo 'Uso: copias.sh verify archivo.dump trofeu_restore_nombre' >&2
      exit 2
    fi
    docker exec "$DB_CONTAINER" sh -ec '
      export PGPASSWORD="$POSTGRES_PASSWORD"
      createdb -U supabase_admin "$1"' backup-verify "$3"
    docker exec -i "$DB_CONTAINER" sh -ec '
      export PGPASSWORD="$POSTGRES_PASSWORD"
      psql -U supabase_admin -d "$1" -v ON_ERROR_STOP=1 -c "create schema trofeu_private authorization trofeu_app"
      pg_restore -U supabase_admin --exit-on-error --no-owner --no-acl --role=trofeu_app --schema=trofeu_private -d "$1"
      ' backup-verify "$3" <"$2"
    docker exec -i "$DB_CONTAINER" sh -ec '
      PGPASSWORD="$POSTGRES_PASSWORD" psql -U supabase_admin -d "$1" -v ON_ERROR_STOP=1
      ' backup-verify "$3" <<'SQL'
select revision,
       (select count(*) from json_object_keys(draft::json->'book')) as draft_matches,
       (select count(*) from json_object_keys(published::json)) as published_matches,
       (select count(*) from trofeu_private.published_versions) as versions,
       (select count(*) from trofeu_private.history) as history_rows
from trofeu_private.workspace where id=1;
SQL
    ;;
  *)
    echo 'Operaciones: backup, verify.' >&2
    exit 2
    ;;
esac
