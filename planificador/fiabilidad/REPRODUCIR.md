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
