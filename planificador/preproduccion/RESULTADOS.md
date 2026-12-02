# Resultados de preproducción · 2 de diciembre de 2026

Preproducción arrancada con PostgreSQL 17.6 de Supabase y GoTrue v2.188.1. El proyecto alojado y la aplicación pública se conservaron. No se contrató ningún servicio adicional.

| Comprobación | Resultado observado |
| --- | --- |
| Datos iniciales | 146 partidos, 51 equipos, seis categorías, seis instalaciones y 14 configuraciones de terreno en PostgreSQL. El candidato publicado en preproducción corresponde a la revisión 1. |
| Núcleo y HTTP | 16 pruebas de Node y 13 pruebas de integración pasaron. La suite HTTP usó PostgreSQL real en una base desechable y Supabase Auth local. |
| Roles | Admin, superadmin y responsable de campo autenticados. Las operaciones de calendario se restringen a administradores. Solo superadmin pudo conceder y revocar un campo. Las lecturas de actas y las escrituras fuera del terreno asignado fueron rechazadas. |
| Sesiones | Se probó el cierre en un dispositivo y el mantenimiento de la segunda sesión correspondiente a la misma cuenta. Las solicitudes sin sesión válida y las de origen cruzado se rechazaron. |
| Actas | Gol, tarjeta amarilla, doble amarilla con jugador identificado, roja, cálculo de Fair Play, anulación y reapertura de un partido cerrado. Las peticiones repetidas con la misma referencia no duplicaron acontecimientos. Se rechazó el cierre con un marcador desactualizado y la rectificación de una fase con cruces dependientes iniciados. |
| Jugadores | Alta de un dorsal sin nombre y vinculación de los eventos al equipo del jugador. La interfaz mantiene los nombres de equipos del calendario. |
| Calendario | Retrasos de 30, 60 y 120 minutos, intercambio, cambio de campo, incompatibilidad F11/F7/8, cierre de media instalación y reorganización de cierre parcial con CP-SAT. Los conflictos bloquearon la publicación. Se restauró una versión publicada como borrador y se volvió a publicar con confirmación. |
| Navegador | Chromium a 1280, 768 y 390 píxeles. Se verificaron los cinco idiomas, planificación, publicación, acta de campo y una petición interrumpida antes de llegar al servidor. En dos contextos independientes de escritorio y móvil, una edición simultánea se guardó y la otra recibió 409. Se usó emulación móvil. |
| RLS | Las 10 tablas de `trofeu_private` tienen RLS habilitada. Los roles `anon` y `authenticated` carecen de acceso al esquema y a sus tablas. El usuario de aplicación carece de acceso al esquema `auth`. Las rutas de actas y asignaciones se probaron por rol y campo. |
| Copia de seguridad | Se generó un volcado privado y se restauró el esquema deportivo en `trofeu_restore_entrega`. Se inició una instancia de la aplicación sobre la copia y con Auth aislado. La API devolvió el mismo catálogo, 146 partidos publicados, la revisión 1 y un borrador sin conflictos bloqueantes. |

## Simulación de competición

Se registraron los resultados de 26 partidos el día 27, 64 el día 28 y 56 el día 29. Los diez grupos quedaron cerrados y se asignaron los 32 cruces, incluidas las seis finales. Los empates de las eliminatorias se resolvieron por penaltis. En una prueba separada, el empate completo de un grupo bloqueó la asignación automática hasta confirmar el orden oficial. No se trasladaron esos marcadores a la copia para revisión personal.

## Pendiente

La URL externa queda aplazada por indicación del organizador. Sigue pendiente comprobar el acceso por Internet desde dispositivos físicos. El ensayo cubre los servicios aislados y las rutas compatibles de esta aplicación. Quedan fuera una migración al proyecto alojado, la ejecución de sus RPC SQL con cuentas reales y la restauración de sesiones Auth existentes. La copia de datos deportivos sí se restauró y se comprobó a través de la aplicación.
