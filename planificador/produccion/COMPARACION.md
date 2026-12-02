# Comparación y estado de preparación

Inspección del 2 de diciembre de 2026. El proyecto alojado contiene 146 partidos, 51 equipos y seis categorías. Los nombres, categorías y grupos de los 51 equipos coinciden. Los 146 partidos coinciden en identificador, fase, rivales u orígenes y grupo. La preproducción aislada usa seis sedes y 14 terrenos. El proyecto alojado tiene cinco sedes y ocho terrenos. Se conserva la numeración existente de campos y se añaden tres terrenos F11 en sedes mixtas y los tres terrenos de Can Cantó.

## Modelo y diferencias

| Área | Preproducción aislada | Proyecto alojado |
| --- | --- | --- |
| Catálogo y calendario | Catálogo en `catalog`, con JSON por entidad. `workspace` guarda borrador, publicada y revisión. `published_versions` e `history` guardan versiones y acciones. | `categories`, `teams`, `venues`, `pitches` y `matches` normalizadas. El horario público reside en `matches`. Sin tablas de borrador, revisiones ni historial equivalente. |
| Marcadores y eventos | `scores` y `match_events` con cálculo y control transaccional de la API Python. | Resultados y modo de juego en `matches`, eventos relacionales en `match_events`, identidad UUID, índice de petición y disparador de cálculo. |
| Jugadores | Dorsal temporal por equipo y nombre opcional, con clave de texto. | `players` con UUID y relación con equipo. Los dorsales temporales del ensayo no se trasladan. |
| Clasificaciones | `official` guarda orden validado. La API puede resolver automáticamente los cruces al disponer de resultados suficientes. | `group_qualifications` con posición, equipo, confirmador y fecha. Dos RPC reservadas a superadmin confirman el orden y asignan las eliminatorias. |
| Identidad y asignación | GoTrue independiente con cuentas de prueba. `field_assignments` por correo de prueba y `revoked_tokens` local. | `auth.users`, `user_roles` y `field_assignments` basados en UUID. Las asignaciones conservan auditoría de alta. |
| RLS y RPC | Diez tablas privadas con RLS, sin permisos API. Sin RPC SQL propias en el esquema privado. Reglas en el servidor. | Diez tablas públicas con RLS, 16 políticas, 43 restricciones, 16 índices y 14 funciones SQL del esquema público inventariadas. Las definiciones exactas y permisos están en el JSON. |

Los scripts operan sobre el modelo alojado. No copian las tablas privadas, las identidades de prueba, las sesiones, ni los resultados simulados. El disparador alojado comprueba que el terreno admite el formato. Las demás condiciones deportivas del candidato se comprobaron con el verificador antes de generar la migración.

## Seis roles

| Rol | Efecto observado en el modelo alojado reconstruido |
| --- | --- |
| superadmin | Acceso de administración, asignación de campos, confirmación oficial de grupos y asignación de cruces. |
| admin | Administra catálogo, resultados y eventos. Las dos RPC de confirmación de grupos y asignación exigen superadmin. |
| competition | El esquema acepta el rol. Las políticas actuales no le delegan gestión deportiva y el panel actual no le da acceso de edición. |
| field_operator | Gestiona el acta de partidos con campo asignado. No puede editar directamente `matches`. |
| communication | El esquema acepta el rol. Sin permiso de edición deportiva ni acceso a actas en las políticas actuales. |
| advertising | El esquema acepta el rol. Sin permiso de edición deportiva ni acceso a actas en las políticas actuales. |

El proyecto alojado tiene una asignación de rol superadmin y una de field_operator. Los seis roles se verificaron con identidades sintéticas en el ensayo, sin suplantar usuarios reales ni modificar sus asignaciones.

## Seguridad y compatibilidad

- La API alojada sirvió sin sesión las cinco tablas deportivas públicas y rechazó la lectura de jugadores, eventos, clasificaciones oficiales, asignaciones y roles. La tabla de equipos tiene columnas opcionales de foto y escudo sin valores en el inventario actual. Antes de cargar fotos, confirma su carácter público.
- El inventario mostró `TRUNCATE`, `REFERENCES` y `TRIGGER` en clasificaciones para roles de API. La migración retira estos privilegios y permite que la política ya existente filtre el acceso de lectura de administradores. RLS filtra las filas de consultas y escrituras ordinarias. Los privilegios de mantenimiento se controlan por separado.
- Las RPC de actas existentes pueden iniciar un partido asignado, registrar y anular eventos y finalizar un empate eliminatorio con penaltis. El disparador vuelve a calcular marcador y Fair Play. El ensayo confirmó que repetir la referencia de un gol no duplica el marcador.
- La RPC alojada de eventos de campo no recibe un identificador de jugador. La de estado no recibe la revisión esperada. Tampoco existe una RPC alojada equivalente a la reapertura controlada de preproducción. La anulación por administrador en el modelo alojado requiere un procedimiento para proteger las dependencias de eliminatorias.
- El editor alojado admite escritura directa de partidos por administradores. El verificador integral, la edición de borrador, los bloqueos y la recuperación de versiones de preproducción requieren integrar el servidor con el modelo definitivo y probar el flujo sobre un entorno remoto autorizado. El SQL incluido publica el candidato validado y conserva una instantánea anterior para reversión.
- Chromium local comprobó los cinco selectores de idioma y la carga de las tres imágenes, incluidos los bloques de patrocinio. El código de interfaz de preproducción se conserva. El panel privado contiene todavía textos fijos en castellano.

## Pruebas ejecutadas

La publicación insertó una instalación y seis terrenos, actualizó 146 filas y localizó todos los partidos en su terreno y hora. La reconstrucción SQL ejecutó las RPC alojadas con marcador en directo, corrección, confirmación de grupos, resolución por penaltis y asignación de 32 eliminatorias y seis finales. La reversión recuperó las 146 filas previas, sus horarios y el terreno previo, dejó cinco sedes y ocho terrenos y eliminó el esquema de publicación. En otro ensayo quedó bloqueada al detectar un partido en juego y conservó los 146 horarios publicados. La inspección del alojamiento fue de solo lectura.

## Pendiente antes de habilitar toda la versión

- Confirmar quién utilizará cada cuenta y asignar terrenos reales. Decidir qué tareas corresponden a competición, comunicación y publicidad antes de delegar permisos.
- Verificar las cuentas y los desplazamientos de sede de prueba desde dispositivos físicos por Internet. La vista externa está aplazada.
- Integrar el planificador privado alojado, el control de revisiones de actas, la gestión por jugador para campo y la rectificación de partidos cerrados. Verificar permisos y dependencias antes de activar esas operaciones.
- Completar la traducción del panel privado y validar el tratamiento de imágenes públicas de equipos antes de incorporar fotografías.
