#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${PGHOST:?Define PGHOST en el entorno}"
: "${PGDATABASE:?Define PGDATABASE en el entorno}"
: "${PGUSER:?Define PGUSER en el entorno}"
if [[ "$PGHOST" != 127.0.0.1 && "${PGSSLMODE:-}" != verify-full ]]; then
  echo 'La conexión remota requiere PGSSLMODE=verify-full.' >&2
  exit 2
fi
if [[ $# != 1 || -e "$1" ]]; then
  echo 'Uso: copiar-integracion.sh archivo-nuevo.dump' >&2
  exit 2
fi
set -o noclobber
pg_dump --format=custom --schema=public --schema=trofeu_private >"$1"
pg_restore --list "$1" >/dev/null
sha256sum -- "$1"
