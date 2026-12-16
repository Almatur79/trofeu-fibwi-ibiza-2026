# Campos operativos y segunda revisión del panel

El catálogo operativo de la versión alojada se obtiene cruzando el inventario de partidos con el catálogo de campos. La API pública, el catálogo integrado y el planificador comparten el criterio. El planificador y la gestión de actas de un operador se limitan además a su asignación. Los catálogos históricos siguen disponibles en el escenario de ensayo de 146 partidos.

El calendario aprobado utiliza Can Cantó · F11, Es Putxet 1 y 2, Kiko Serra 1 y 2, Sant Antoni, Sant Josep · F11 y Sant Rafel 1 y 2. La comprobación de preproducción contabilizó 16 registros de catálogo y nueve campos en el calendario.

## Pruebas

- Chromium a 320, 375, 390, 430, 820 y 1440 px. El navegador comprobó los selectores de Partidos, Control de competición, Incidencias, Comité y Planificador, el orden cronológico, los encuentros distintos de Kiko Serra 1 y 2 y el marcado sin resultado de un encuentro programado.
- PostgreSQL desechable. Se finalizaron los 140 partidos en las tres ramas de Sub-11. Se comprobó el conjunto exacto de nueve campos contra el catálogo más amplio y se revirtieron los resultados ficticios. El ensayo de once sesiones conservó el aislamiento por campo y la deduplicación.
- Regresión. 89 pruebas Node y 33 Python superadas.

[Registro local](campos-iphone-pruebas.jsonl) · [Capturas](capturas/campos-iphone)

La revisión física previa confirmó la apertura de los selectores nativos y el comportamiento de Kiko Serra 1 y 2. El ajuste de ancho de los controles de hora de esta versión sigue pendiente de revisión física en Safari.

## Reversión

El tag `trofeu-restauracion-campos-iphone` fija el commit anterior `05f65c0c082b264a1144d6349faeadd1b1fc018b` y el despliegue privado `dep-dch3c9s0916s739qqnc0`. Se puede seleccionar ese despliegue en Events de Render y usar Rollback. Verificar el estado de salud y que la portada y la API siguen protegidas. El cambio carece de migraciones.
