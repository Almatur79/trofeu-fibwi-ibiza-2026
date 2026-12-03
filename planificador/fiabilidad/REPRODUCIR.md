# Reproducir la auditoría

Usa una copia PostgreSQL desechable y Supabase Auth de pruebas. Los proveedores de producción y la URL pública quedan fuera de estos comandos. La simulación y los ensayos de actas escriben en su copia local.

## Código y reglas

Desde la raíz, instala las dependencias de planificación y preproducción en el entorno virtual.

```bash
node --test planner-core.test.cjs
python planificador/pruebas.py
python planificador/fiabilidad/pruebas.py
go test -race planificador/fiabilidad/gateway/*.go
```

El oráculo usa la semilla 20261229 para clasificaciones y la siguiente para torneos. Para medir ramas ejecuta las pruebas con `coverage run --branch`. La cobertura informada combina la suite SQLite y sesiones HTTP instrumentadas, y se restringe a `acta.py`, `alojado.py`, `competicion.py`, `modelo.py` y `servidor.py`.

## Copias HTTP y cortes

Reconstruye bases de prueba siguiendo [el procedimiento de integración](../produccion/INTEGRACION.md). Instala además `auditar_cambios_partidos`. Elige nombres `trofeu_fiabilidad`, `trofeu_fiabilidad_b` y `trofeu_fiabilidad_c`. Asigna un usuario de campo a `rafel1`. Usa un fichero privado JSON por copia con DSN de loopback y las cuentas sintéticas.

- Con la primera copia en 3013, ejecuta `probar_integracion.py ARCHIVO --port 3013`. Con la segunda, ejecuta `probar_integracion.py ARCHIVO --port 3014 --away-wins`.
- En la primera copia ya simulada, ejecuta `python planificador/fiabilidad/interrupciones.py ARCHIVO`. El script aísla los cortes en un servidor temporal. Las dependencias compartidas siguen funcionando.
- En la tercera copia, que empieza sin publicar y escucha en 3015, ejecuta en este orden `node planificador/fiabilidad/reenvio.cjs ARCHIVO`, `python planificador/fiabilidad/dependencias.py ARCHIVO` y `python planificador/fiabilidad/sorteo.py ARCHIVO`.
- Ejecuta `integridad.sql` y `../produccion/comprobar-integracion.sql` en la copia operativa y tras su restauración. En el ensayo de publicación fallida se instaló un disparador transitorio en la copia desechable para forzar un error en `u11-final`. Después del error se comprobó que la transacción había conservado la revisión cero, cero horarios, cero versiones y cero entradas de auditoría. El disparador se retiró al terminar.
- Para navegador público ejecuta `node planificador/fiabilidad/accesibilidad.cjs RUTA_AXE` con Chromium y Playwright. El argumento opcional carga Axe 4.10.3 como instrumentación de prueba.

## Carga de lectura

Arranca el servidor Python de prueba en 3011. La pasarela se compila con `go build -o trofeu-gateway planificador/fiabilidad/gateway/main.go` y escucha por defecto en `127.0.0.1:3012`. Mide ambos recorridos con `python planificador/fiabilidad/carga.py --port 3011` y `--port 3012`. El cliente se limita a esos dos puertos locales. Los resultados incluyen éxitos, fallos, latencias y un contraste del cuerpo de cada respuesta.

El modo de prueba del servidor está separado de la puesta en servicio. Antes del ensayo externo, revisa [los criterios de autorización](INFORME.md#criterios-de-autorización).

## Segunda fase

Las pruebas de certificación matemática y HTTP se ejecutan desde la raíz con:

```bash
python planificador/fiabilidad/simulacion_masiva.py
python planificador/fiabilidad/simulacion_http.py --count 100
```

La primera usa la semilla 2026122902. La segunda usa 2026120301 y crea una base SQLite temporal para cada torneo. Los registros de la certificación separan estas dos ejecuciones.

Para la carga mixta prepara solo una reconstrucción localhost llamada trofeu_certificacion. Arranca el servidor integrado en 3017, la pasarela en 3016, y pasa al script carga_con_acta.py el archivo privado de cuentas y los PID de ambos procesos. Para la prueba sostenida prepara una reconstrucción diferente con nombre trofeu_cert_sostenida. Arranca el servidor en 3019 y la pasarela en 3018 apuntando hacia él. El script sostenida.py acepta 30 o 60 minutos. Solo informa un checkpoint tras transcurrir el tiempo real correspondiente.

Para el paquete autónomo, instala ReportLab 4.4.4 en el entorno de generación y ejecuta generar_emergencia.py con el directorio de destino. Verifica los manifiestos y cruza los identificadores con el calendario activo antes de imprimir. [Dictamen actual](DICTAMEN-CERTIFICACION.md)

La última compilación de ensayo usó Go 1.27.4 para Linux/amd64. La distribución descargada coincidió con el SHA-256 7226736c2339719cda28fbf3a54d71aa63bcefe376e98cef00034268dab24840 publicado en el manifiesto oficial. Verifica versión con soporte y huella de la plataforma correspondiente antes de compilar el binario de despliegue. [Historial de versiones de Go](https://go.dev/doc/devel/release)

Si la base en línea de Go no es accesible, recupera el repositorio oficial `golang/vulndb`. Para reproducir esta auditoría usa la revisión `d8a8b1ad05e834fdd40b66c80c618ec7a557ba53`. Para una auditoría nueva usa la revisión vigente y anótala en la evidencia. Genera el índice en un directorio vacío y analiza el binario que vas a desplegar.

```bash
python planificador/fiabilidad/preparar_avisos_go.py RUTA_VULNDB/data/osv /RUTA/DB_LOCAL
govulncheck -mode=binary -db file:///RUTA/DB_LOCAL RUTA_BINARIO
```

[Catálogo oficial de Go](https://github.com/golang/vulndb)

## Carga con HTTPS

Prepara una reconstrucción exclusiva `trofeu_cert_https` o `trofeu_cert_https_v2` en 55432 y GoTrue local en 55999. Compila la pasarela con la versión mantenida, genera un certificado de ensayo con SAN IP 127.0.0.1 y conserva la clave fuera del repositorio. Usa puertos de aplicación 3041, público 3040 y operaciones 3016, todos en loopback. El cliente valida la CA de ensayo. El perfil abre conexiones TLS nuevas en cada ráfaga. Se cierra un acta de prueba y se reinicia el backend.

```bash
python planificador/fiabilidad/ensayar_https.py CREDENCIALES BINARIO CERTIFICADO CLAVE CARPETA_LOGS
```

[Configuración candidata](../produccion/https/README.md)

El perfil vigente de carga usa 500 lectores concurrentes y un pico extraordinario de 1.000. Para una campaña sostenida en loopback con CA local, añade `--minutes 30` o `--minutes 60` al comando `ensayar_https.py`. Las herramientas de carga por HTTP conservan el perfil anterior con `--historical` para reproducción de archivo. [Criterios vigentes](CAPACIDAD-OPERATIVA.md)
