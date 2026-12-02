# Preproducción aislada del Trofeu fibwi Ibiza 2026

Esta fase parte de `fd92179`. El servidor sirve la aplicación existente con un catálogo de 146 partidos, 51 equipos, seis categorías y seis instalaciones. Usa contenedores independientes de Supabase PostgreSQL y Supabase Auth, en los puertos de loopback 55432 y 55999. La aplicación escucha en el puerto local 3000. No se contrató un proyecto alojado ni se activó una vista previa externa.

## Iniciar y verificar

Ejecuta estos pasos desde la raíz del repositorio con Docker Compose y un entorno virtual Python. El fichero de secretos se crea fuera del repositorio con permisos 0600. Solo se genera una vez por entorno.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r planificacion/requirements.txt -r planificador/preproduccion/requisitos.txt
dir=planificador/preproduccion
envfile=.planificador/preproduccion.env
.venv/bin/python "$dir/preparar.py" secrets "$envfile"
docker compose --env-file "$envfile" -p trofeu-preprod -f "$dir/compose.yaml" up -d --wait db
.venv/bin/python "$dir/preparar.py" roles "$envfile"
docker compose --env-file "$envfile" -p trofeu-preprod -f "$dir/compose.yaml" up -d auth
curl --fail http://127.0.0.1:55999/health
.venv/bin/python "$dir/preparar.py" accounts "$envfile"
source "$envfile"
TROFEU_SUPABASE_DB="postgresql://trofeu_app:$APP_DB_PASSWORD@127.0.0.1:55432/postgres" \
TROFEU_SUPABASE_AUTH=http://127.0.0.1:55999 \
.venv/bin/python planificador/servidor.py --port 3000
```

El directorio `.planificador` permanece excluido de Git. Las cuentas `admin@trofeu.test`, `superadmin@trofeu.test` y `campo@trofeu.test` tienen contraseñas independientes. El panel de superadministración puede asignar o retirar un terreno al responsable de prueba, que empieza con Sant Rafel 1. Los partidos asignados se gestionan desde **Responsable de campo**. El centro de control permite crear dorsales sin nombres. Se pueden usar en el acta de partido y editar el nombre más adelante.

La publicación requiere confirmación y genera una versión de calendario. El gestor puede recuperar una versión como borrador, revisarla y publicar otra. Si un partido ya tiene actividad, se protege su turno publicado. La edición simultánea usa revisiones y bloqueo transaccional. En incidencias, un cambio sin propuesta verificada conserva el borrador.

## Seguridad y alcance

- El servidor impide configurar una base o servicio Auth remoto. Supabase Auth autentica cuentas de prueba y usa sesiones de 15 minutos. El cierre de sesión revoca el acceso de ese dispositivo.
- El esquema `trofeu_private` usa RLS y carece de permisos para `anon` y `authenticated`. El proceso utiliza un usuario de base restringido al esquema de la aplicación. La comprobación de rol y asignación ocurre en el servidor en cada operación.
- Las RPC que usa la interfaz se ejecutan como rutas del servidor de preproducción. Se probaron sus permisos en ese entorno. Las firmas y privilegios de las RPC existentes del proyecto público se inspeccionaron en lectura. Esta arquitectura aún no valida una integración directa con PostgREST alojado.
- Un responsable puede tramitar actas de los partidos publicados de sus campos. Solo un administrador puede reabrir un marcador cerrado y únicamente si su rectificación no afecta a un cruce ya iniciado. La anulación conserva el acontecimiento previo y vuelve a calcular goles y Fair Play.
- El torneo se prueba con nombres reales de equipos y con dorsales sintéticos. Se ha pospuesto la URL externa por indicación del organizador.

## Copia y recuperación

Las copias contienen el esquema deportivo y el de Auth. Guárdalas fuera de Git en una ubicación protegida. Los secretos del entorno se resguardan por separado.

```bash
bash planificador/preproduccion/copias.sh backup .planificador/preprod-01.dump
bash planificador/preproduccion/copias.sh verify .planificador/preprod-01.dump trofeu_restore_01
```

La verificación restaura el esquema deportivo en una base nueva y muestra los conteos de partidos, versiones e historial. Para recuperar un entorno, provisiona contenedores aislados, verifica primero la copia, restaura el esquema deportivo, transfiere su propiedad al rol de aplicación y provisiona de nuevo las cuentas de prueba. Verifica los conteos y publica un borrador de prueba antes de volver a habilitar el acceso. La recuperación de las sesiones existentes de Auth queda fuera del ensayo. La prueba verificada restaura datos deportivos y crea sesiones nuevas.

## Pruebas

- `node --test planner-core.test.cjs` para el motor de planificación.
- `.venv/bin/python planificador/pruebas.py` para ejecutar la suite con SQLite temporal.
- Para repetir la suite con Supabase, crea la base desechable local `trofeu_pruebas` y autoriza a `trofeu_app` en su esquema `trofeu_private`. Exporta las tres contraseñas de ensayo, `TROFEU_TEST_AUTH=http://127.0.0.1:55999` y `TROFEU_TEST_PG` con la conexión local a `trofeu_pruebas`. La suite reinicia sus tablas en cada caso.
- `node planificador/pruebas-navegador.cjs` prueba Chromium sobre una copia desechable independiente. Configura `TROFEU_TEST_URL`, `TROFEU_TEST_PASSWORD` y `TROFEU_TEST_FIELD_PASSWORD`. Se prueba el calendario antes y después de publicar.

Consulta [los resultados observados](RESULTADOS.md).
