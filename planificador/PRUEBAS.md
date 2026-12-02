# Pruebas del planificador del Trofeu fibwi Ibiza 2026

Se partió de la rama `desarrollo/control-deportivo` (`a57592c`). Sus 11 pruebas pasaron antes de integrar los cambios. La rama de trabajo también conserva el calendario candidato original, con sus 146 partidos, 51 equipos y seis categorías.

| Prueba | Resultado |
| --- | --- |
| Núcleo en Node | 16 pruebas superadas. Incluyen conflictos, bloqueos, deshacer, filtros y resultado por penaltis. |
| Integración HTTP | 10 pruebas superadas con una base SQLite temporal. |
| Chromium a 1280, 768 y 390 píxeles | Inicio de sesión, cinco idiomas, arrastre de partidos, intercambio, deshacer, controles adaptados, publicación y registro de un resultado. A 390 píxeles se usó una vista emulada. |
| Retrasos de 30, 60 y 120 minutos | Los conflictos aparecen en el borrador y bloquean la publicación mientras sigan abiertos. |
| Incidencias | Un cierre parcial se reorganizó con CP-SAT. Un cierre de una mitad bloquea el uso F11 simultáneo y permite la otra mitad F7/8. Se comprobó el tratamiento de un cierre de jornada y de un partido bloqueado. |
| Protección deportiva | El verificador revisa todas las trayectorias posibles. Se forzaron conflictos de CD Génova y CE Cide en eliminatorias todavía sin asignar. |
| Permisos y persistencia | Sesiones revocadas, peticiones ajenas al origen, permisos de campo, confirmación de publicación, revisiones concurrentes, historial, deshacer y separación de borrador y copia publicada. |
| Excel | Se abrió el archivo generado y se verificó la presencia de los 146 partidos en las vistas general y por campo. |

## Simulación de los tres días

Se registraron resultados sintéticos en orden cronológico por la API de la aplicación. La simulación comprobó la resolución de equipos antes de registrar cada eliminatoria. También verificó el resultado de las tandas, las seis finales y el bloqueo de los partidos con actividad deportiva.

| Jornada | Partidos finalizados |
| --- | ---: |
| 27 de diciembre | 26 |
| 28 de diciembre | 64 |
| 29 de diciembre | 56 |
| Total | 146 |

Se cerraron diez grupos, se asignaron los 32 cruces eliminatorios y se completaron las seis finales. En otra prueba, un grupo empatado a cero mantuvo los cruces pendientes hasta que un administrador confirmó el orden completo.

## Alcance

La revisión de tablas y políticas de Supabase fue de solo lectura. Las publicaciones, marcadores y cambios de horario descritos aquí se hicieron en la base aislada. El planificador conserva el tiempo deportivo de traslado entre sedes y utiliza marcadores manuales en la copia de pruebas. Los eventos por jugador con cuentas y datos reales requerirán un entorno autorizado de preproducción.
