#!/usr/bin/env bash
set -euo pipefail
umask 077

scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
image=postgres:17

src() {
    docker run --rm -i --mount "type=bind,source=$ca_bundle,target=/run/supabase-ca.pem,readonly" \
        -e PGPASSWORD -e PGHOST -e PGPORT -e PGUSER -e PGDATABASE \
        -e PGSSLMODE -e PGSSLROOTCERT -e PGCONNECT_TIMEOUT -e PGOPTIONS "$image" "$@"
}

target() {
    docker exec -i "$container" "$@"
}

prepare_restore() {
    target psql -U postgres -Xq -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA public;
CREATE SCHEMA extensions;
CREATE EXTENSION pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION "uuid-ossp" WITH SCHEMA extensions;
CREATE ROLE anon NOLOGIN;
CREATE ROLE authenticated NOLOGIN;
CREATE ROLE service_role NOLOGIN;
CREATE ROLE authenticator NOLOGIN;
CREATE ROLE supabase_admin NOLOGIN;
CREATE ROLE supabase_auth_admin NOLOGIN;
CREATE ROLE supabase_storage_admin NOLOGIN;
CREATE ROLE dashboard_user NOLOGIN;
CREATE ROLE trofeu_worker NOLOGIN;
CREATE ROLE trofeu_preprod NOLOGIN;
SQL
}

restore() {
    prepare_restore || return 1
    target pg_restore -U postgres -d postgres --single-transaction --exit-on-error \
        --no-owner --no-acl < "$work/db.dump" || return 1
    target psql -U postgres -XqAt -F '|' -v ON_ERROR_STOP=1 \
        < "$scripts/huellas.sql" > "$work/restored.tsv" || return 1
    cmp -s "$work/source.tsv" "$work/restored.tsv"
}

encrypt() {
    local output=$1
    tar -C "$work" -cf - db.dump source.tsv scope.txt |
        gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 \
            --symmetric --cipher-algo AES256 --s2k-mode 3 --s2k-digest-algo SHA512 \
            --s2k-count 65011712 --output "$output" 3<<<"$passphrase"
    # Check that the retained artifact decrypts to the exact archive contents.
    gpg --batch --pinentry-mode loopback --passphrase-fd 3 --decrypt "$output" \
        3<<<"$passphrase" | tar -C "$work" --compare -f -
}

connection_failure() {
    local diagnostic=$1
    if grep -Eqi 'certificate verify failed|root certificate|certificate.*(hostname|match)|SSL error' "$diagnostic"; then
        echo 'Diagnóstico: falló la verificación TLS del pooler.' >&2
    elif grep -Eqi 'password authentication failed|invalid password|authentication failed|Wrong password' "$diagnostic"; then
        echo 'Diagnóstico: el pooler rechazó la contraseña PostgreSQL.' >&2
    elif grep -Eqi 'Tenant or user not found|tenant.*not found' "$diagnostic"; then
        echo 'Diagnóstico: el pooler no reconoce el proyecto o usuario.' >&2
    elif grep -Eqi 'could not translate host|timeout expired|connection refused|network is unreachable|operation timed out' "$diagnostic"; then
        echo 'Diagnóstico: el runner no alcanzó el pooler.' >&2
    elif grep -Eqi 'permission denied|does not exist' "$diagnostic"; then
        echo 'Diagnóstico: no se pudo leer la marca de identidad en PostgreSQL.' >&2
    else
        echo 'Diagnóstico: el pooler cerró o rechazó la conexión. Se omitió el diagnóstico privado.' >&2
    fi
}

main() {
    : "${RUNNER_TEMP:?Falta el directorio privado del runner}"
    if [[ -z ${BACKUP_INPUT:-} ]]; then
        echo 'El job no recibió TROFEU_PREPROD_BACKUP. Comprueba el secreto del entorno respaldo-preproduccion.' >&2
        exit 1
    fi
    mapfile -t values <<< "${BACKUP_INPUT//$'\r'/}"
    unset BACKUP_INPUT
    while (( ${#values[@]} > 2 )) && [[ -z ${values[-1]} ]]; do
        unset 'values[-1]'
    done
    if [[ ${#values[@]} != 2 || -z ${values[0]} || -z ${values[1]} ]]; then
        echo 'El secreto debe contener dos líneas no vacías: contraseña de la base y frase de cifrado.' >&2
        exit 1
    fi
    if [[ ${#values[1]} -lt 32 || ${values[0]} == "${values[1]}" ]]; then
        echo 'La frase de cifrado debe ser independiente y tener al menos 32 caracteres.' >&2
        exit 1
    fi
    export PGPASSWORD=${values[0]}
    passphrase=${values[1]}
    unset values
    export PGHOST=aws-0-eu-central-1.pooler.supabase.com PGPORT=5432
    export PGUSER=postgres.xlazediodcplxnkusakb PGDATABASE=postgres
    ca_bundle="$scripts/supabase-preproduccion-ca.pem"
    if [[ ! -s $ca_bundle ]] || ! openssl x509 -in "$ca_bundle" -noout -checkend 0 >/dev/null 2>&1; then
        echo 'Falta el certificado CA público vigente descargado del panel de Supabase de preproducción.' >&2
        exit 1
    fi
    export PGSSLMODE=verify-full PGSSLROOTCERT=/run/supabase-ca.pem PGCONNECT_TIMEOUT=8
    export PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=90000 -c timezone=UTC'
    work=$(mktemp -d "$RUNNER_TEMP/trofeu-respaldo.XXXXXX")
    container="trofeu-restore-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-1}"
    export GNUPGHOME="$work/gnupg"
    mkdir -m 700 "$GNUPGHOME"
    trap 'docker rm -f "$container" >/dev/null 2>&1 || true; rm -rf "$work"' EXIT

    local probe
    probe=$(src psql -XqAt -v ON_ERROR_STOP=1 -c "
        SELECT project_ref, current_setting('server_version_num')::int/10000,
               (SELECT count(*) FROM public.players),
               (SELECT count(*) FROM public.coaches),
               (SELECT count(*) FROM storage.objects)
        FROM trofeu_private.preprod_identity WHERE id=1" 2>"$work/diagnostico") || { connection_failure "$work/diagnostico"; exit 1; }
    if [[ $probe != 'xlazediodcplxnkusakb|17|0|0|0' ]]; then
        echo 'Identidad, versión o alcance de datos incompatibles con este respaldo.' >&2
        exit 1
    fi

    src psql -XqAt -F '|' < "$scripts/huellas.sql" > "$work/source.tsv" 2>"$work/diagnostico" || { echo 'No se pudieron leer las huellas de origen.' >&2; exit 1; }
    src pg_dump --format=custom --lock-wait-timeout=8s \
        --schema=public --schema=trofeu_private --schema=auth \
        --schema=storage --schema=supabase_migrations > "$work/db.dump" 2>"$work/diagnostico" || { echo 'Falló el volcado PostgreSQL.' >&2; exit 1; }
    src psql -XqAt -F '|' < "$scripts/huellas.sql" > "$work/after.tsv" 2>"$work/diagnostico" || { echo 'No se pudieron cotejar las huellas de origen.' >&2; exit 1; }
    cmp -s "$work/source.tsv" "$work/after.tsv" || { echo 'Cambió el inventario durante la copia.' >&2; exit 1; }
    unset PGPASSWORD
    docker run -d --name "$container" --network none \
        -e POSTGRES_HOST_AUTH_METHOD=trust "$image" >/dev/null
    for _ in {1..30}; do
        if target pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then break; fi
        sleep 1
    done
    restore >"$work/diagnostico" 2>&1 || { echo 'La restauración local falló o sus huellas no coinciden.' >&2; exit 1; }
    printf '%s\n' 'xlazediodcplxnkusakb' 'public trofeu_private auth storage supabase_migrations' \
        'Restauración PostgreSQL desechable y cotejo fila a fila. La copia conserva ACL y propietarios.' \
        'Roles globales, binarios de Storage y configuración del proveedor quedan fuera del volcado.' > "$work/scope.txt"
    mkdir -m 700 "$RUNNER_TEMP/trofeu-cifrado"
    encrypt "$RUNNER_TEMP/trofeu-cifrado/respaldo.tar.gpg"
    if (( $(stat -c %s "$RUNNER_TEMP/trofeu-cifrado/respaldo.tar.gpg") > 1048576 )); then
        echo 'El archivo supera el límite de 1 MiB para este ensayo. Se cancela la subida.' >&2
        exit 1
    fi
    (cd "$RUNNER_TEMP/trofeu-cifrado" && sha256sum respaldo.tar.gpg > respaldo.tar.gpg.sha256)
    printf 'Restauración y cifrado verificados en %s tablas.\n' "$(wc -l < "$work/source.tsv")"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main; fi
