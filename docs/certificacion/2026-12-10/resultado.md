# Certificación interna del 10 de diciembre de 2026

**NO APTO para producción.** Base Git `3c458e1`. Implementación del importador `c12ab98` y comprobaciones de estructura XLSX `3ff0ed5`. Se conservan el calendario y los resultados oficiales. Las escrituras de prueba se hicieron en una reconstrucción local o en bases temporales. Las comprobaciones alojadas fueron de lectura.

## Importador Excel

- Descarga autenticada con hojas para jugadores y entrenadores. Relectura de la plantilla y validación de dorsales. El lector comprueba los datos reales de la hoja aunque el archivo declare un rango incompleto y comunica la fila cuando detecta una fórmula.
- El RPC vincula la fila de acta con el UUID del jugador registrado, en la misma transacción que la importación y la auditoría. El operador recibe el dorsal sin el nombre del menor. Se elimina el permiso de inserción directa de técnicos desde el rol autenticado y el permiso de lectura directa desde el rol anónimo en jugadores.
- Archivos modificados. `index.html`, `lib/roster-admin.mjs`, `planificador/roster_xlsx.py`, `planificador/servidor.py`, `planificador/alojado.py`, `fixes/roster_import_normalization.sql` y pruebas asociadas.

## Evidencia ejecutada

| Ensayo | Superadas | Fallidas en la ejecución final |
| --- | ---: | ---: |
| `node --test tests/*.test.mjs planner-core.test.cjs` | 65 | 0 |
| `python -m unittest discover -s planificador -p 'test_*.py'` | 15 | 0 |
| `python planificador/pruebas.py` | 18 | 0 |
| `python planificador/fiabilidad/pruebas.py` | 7 | 0 |
| Regresión de importación SQL en PostgreSQL 17 con reversión | 1 | 0 |
| Regresión de resultado nulo, penaltis y ganador/perdedor SQL con reversión | 1 | 0 |
| Adaptador Python/PostgreSQL que acredita el UUID importado en un gol ficticio | 1 | 0 |
| Chromium emulado a 390 px con decodificador y RPC simulados | 1 | 0 |
| Simulación HTTP histórica aislada con SQLite, 146 partidos y 32 cruces | 1 | 0 |

Las primeras ejecuciones manuales del adaptador PostgreSQL necesitaron corregir el tipo JSON del parámetro y completar la fecha de creación del evento en el fixture. La prueba versionada pasó después de ambas correcciones. [Huella de la simulación](simulacion-http.jsonl)

## Infraestructura y bloqueos

- Render señaló activo el commit `0a23fe2`, con despliegue automático desactivado y plan Free. Los cambios de este bloque están en GitHub. La nueva versión no se desplegó ni se aplicó el SQL corregido al proyecto alojado.
- Supabase de preproducción tenía 146 partidos, sin horarios públicos, jugadores ni técnicos registrados. El RPC de importación existía. También existían el control SQL de resultado nulo y la comprobación de categoría en la resolución de origen. Se confirmó que había concesiones directas de lectura de jugadores al rol anónimo y de inserción de técnicos al rol autenticado. Las políticas RLS también intervienen en el acceso efectivo.
- El ejecutor recibió HTTP 403 del proxy al intentar alcanzar la URL de Render. Falta acceso HTTPS desde el entorno de verificación al dominio `trofeu-ibiza-preproduccion.onrender.com` y una sesión de invitación con cuentas sintéticas para comprobar el recorrido real. Chromium local y PostgreSQL local prueban capas distintas. El recorrido combinado con GoTrue y PostgREST alojados, los seis perfiles en Render y dispositivos físicos quedan pendientes.
- El frontend, la pasarela y el arranque histórico contienen validaciones de inventario de 146. No se ha comprobado el funcionamiento con el inventario definitivo de 143. La validación no requiere importar ni modificar ese calendario.
- Sigue pendiente la matriz completa de permisos efectivos, concurrencia por campos en el entorno de destino, equipaciones, restauración del despliegue actual y verificación de reversión. En consecuencia, alcanzar la certificación del día 12 sigue en riesgo.

El siguiente bloque es comprobar el contrato de inventario del motor y los permisos efectivos del flujo deportivo, y verificar la nueva versión del importador en la preproducción autorizada.
