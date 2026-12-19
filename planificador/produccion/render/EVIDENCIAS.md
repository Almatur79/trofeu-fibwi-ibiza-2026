# Comparativa de preparación

| Comprobación | Preproducción privada | Producción |
|---|---|---|
| Render | Candidata congelada `5cca92c`, despliegue `dep-dcj3htgu01pc73b48u10`. | No hay un servicio oficial separado en el espacio consultado. Receta Docker preparada en esta rama. |
| Supabase | Activo, PostgreSQL 17, región eu-central-1. | El conector muestra `INACTIVE`, región eu-west-1. La consulta SQL de solo lectura devolvió «Database is possibly not accessible at the moment». |
| Inventario | 145 partidos, 53 equipos, 251 jugadores, 61 técnicos y nueve asignaciones. Cero eventos y votos. | Recuento y diferencial pendientes de conexión autorizada. |
| Privacidad | Lectura directa de jugadores denegada tanto a `anon` como a `authenticated`. | La receta inicia cerrada. Pasó el ensayo local de separación de rutas, pero todavía deben verificarse TLS, Auth, RLS y privilegios en el proyecto real. |
| Carga | HTTPS externo de lectura con Supabase real y escrituras bajo carga con PostgreSQL aislado en Render. | Falta una base Supabase desechable y autorizada para el ensayo de escritura con proxy externo. |

## Regresiones ejecutadas

- Go: 12 pruebas con detector de carreras, con cobertura de separación de público y organización y protección de la plantilla del público.
- PostgreSQL desechable: cuatro pruebas de configuración, carga inicial, sincronización posterior, idempotencia, colisiones y bloqueo cuando el destino presenta actividad. También se ejecutaron los SQL de identidad y auditoría en las bases ficticias, con rechazo de la base marcada como preproducción.
- Continuidad: seis pruebas JavaScript de recuperación, deduplicación, revisión y antigüedad de la copia.
- Docker: `docker build --check` sin advertencias. Para construir donde exista un proxy TLS, utilizar la CA de compilación como secreto de BuildKit. Mantener `verify-full` en la conexión de ejecución.

La preparación queda bloqueada para despliegue real hasta disponer del proyecto activo, origen oficial, CA de ejecución, cuenta técnica y diferencial alojado. No se realizaron migraciones, no se consumieron recursos Render nuevos y no se modificó la candidata.

La imagen de producción se construyó localmente con la CA del proxy como secreto de BuildKit. El primer arranque reveló permisos de archivo insuficientes para el usuario sin privilegios. Se corrigieron los permisos de lectura en la imagen y se reconstruyó con huella `sha256:9dda61a2bd9efe8e9a46c7b5d933a48d1e692909f2d42374c54da944fd4a27bd`. La imagen final rechazó correctamente arrancar sin configuración. El mismo usuario pudo leer HTML, Quiz y Premios y se verificó la ausencia de endpoints directos de Supabase en el HTML.
