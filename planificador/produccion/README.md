# Preparación de producción del Trofeu fibwi Ibiza 2026

La versión integrada tiene su propio [procedimiento de instalación y recuperación](INTEGRACION.md). El procedimiento de este archivo corresponde a la vía anterior de publicación del candidato sin planificador.

Paquete preparado desde `ab54fb0`. La inspección del proyecto alojado fue de solo lectura. El ensayo se ejecutó en PostgreSQL local reconstruido a partir del inventario de ese proyecto. Este paquete cubre la publicación del calendario candidato y el ajuste de privilegios de clasificaciones. La puesta en producción de las funciones nuevas del planificador sigue su propia comprobación de integración.

## Archivos

| Archivo | Uso |
| --- | --- |
| `inventario-alojado.json` | Columnas, restricciones, índices, RLS, privilegios, RPC y disparadores observados. Incluye recuentos por rol, sin nombres ni identificadores de usuarios. |
| `catalogo-alojado.json` | Identificadores deportivos y referencias de fase, equipos, sedes y campos. |
| `inventario-aislado.txt` | Esquema observado en la preproducción aislada. |
| `migraciones/*publicar_candidato.sql` | Alta de Can Cantó y seis terrenos, comprobaciones y publicación atómica de los 146 horarios. |
| `migraciones/*reducir_privilegios_clasificaciones.sql` | Ajusta el permiso real de lectura a la RLS existente y retira privilegios de mantenimiento. |
| `revertir-calendario.sql` | Restaura la asignación previa, incluido su sello de modificación. Se detiene si detecta actividad incompatible con una reversión global. |
| `revertir-privilegios.sql` | Retira la lectura añadida. Conserva la retirada de permisos excesivos. |
| `comprobar.sql` | Comprobaciones de solo lectura previas y posteriores. |
| `generar.py`, `publicar.sql.in`, `ensayar.sql` | Regeneración del SQL desde el candidato y ensayo con las RPC existentes. |

## Cuando se autorice el despliegue

1. Ejecuta `comprobar.sql` con un acceso administrativo confirmado al proyecto correcto. Compara los recuentos esperados con el estado vigente. Verifica también el calendario candidato con `generar.py publicar` y comprueba que la salida coincide con la migración versionada.
2. Guarda y verifica una copia de seguridad de las tablas públicas y de sus definiciones, políticas, permisos y funciones. Guarda el archivo con acceso restringido. Usa una sesión administrativa directa con TLS y el cliente `psql -X -v ON_ERROR_STOP=1`; mantén las credenciales fuera del repositorio. Repite el ensayo sobre una copia reciente si cambió el inventario.
3. Reserva una ventana sin edición de actas ni de horarios. Ejecuta los dos archivos de `migraciones/` por orden. Cada archivo se confirma en su propia transacción. Si el primer archivo confirma y el segundo falla, comprueba los resultados, conserva el calendario y reintenta solo el segundo cuando se haya resuelto el error.
4. Repite `comprobar.sql`. Comprueba 146 horarios, 51 equipos, seis categorías, seis instalaciones y 14 terrenos. Revisa las seis finales y abre la aplicación pública en una sesión nueva sin iniciar sesión. Revisa un partido asignado desde una cuenta de campo autorizada, sin iniciar partidos reales para comprobar la conexión.
5. Registra la versión de código, el resultado de las dos transacciones y la huella SHA-256 incluida en el archivo del calendario. La aplicación ya publicada consume `matches`, `venues` y `pitches`. La publicación de horarios se verá allí tras actualizar los datos. Mantén separada la autorización para desplegar una versión nueva de la aplicación.

## Recuperación

Antes de empezar cualquier partido, `revertir-calendario.sql` restaura los campos de agenda y retira las altas de esa publicación. Se bloquea si detecta cambios de horario posteriores, actas, clasificaciones, resultados o asignaciones activas a los nuevos terrenos. Conserva la copia de seguridad independiente.

Tras iniciar la competición, detén la publicación de cambios y conserva actas, usuarios, resultados y clasificaciones. Usa la copia en una base aislada para identificar la diferencia. Corrige el subconjunto de horarios afectado mediante una actualización administrativa revisada. Evita restaurar toda la base pública sobre el estado de competición. Si se hubiera desplegado una versión nueva de la aplicación y fallase, restaura la versión anterior del código y comprueba la lectura del calendario antes de tocar datos.

## Repetir el ensayo local

Desde la raíz del repositorio, genera la reconstrucción con `.venv/bin/python planificador/produccion/generar.py ensayo`. Cárgala en una base vacía local llamada `trofeu_ensayo_produccion` que tenga los roles técnicos `anon` y `authenticated`. Ejecuta las dos migraciones, `ensayar.sql`, `revertir-calendario.sql` y `comprobar.sql` con `ON_ERROR_STOP=1`. El ensayo usa identidades sintéticas y revierte sus actas y resultados. La base anterior al candidato tiene cinco sedes, ocho terrenos y una asignación de prueba existente.

[Comparación y pruebas](COMPARACION.md) · [Guía para la organización](GUIA.md)
