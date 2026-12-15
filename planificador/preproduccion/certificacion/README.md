# Certificación privada y transacción pendiente de aprobación

Proyecto único `xlazediodcplxnkusakb`. La carga sigue pendiente. Los 146 partidos de ensayo conservaron la huella `35e984efac166a7d4a9c1e21395ac7ae`. Los 140 partidos aprobados quedan como fuente inmutable.

## Resultados

- Se aplicó únicamente [el cierre de API directa](cerrar_api.sql) en preproducción. Se archivaron 83 permisos originales. En las comprobaciones SQL, `anon` y `authenticated` carecen de lectura directa en tablas, vistas y columnas de los dos esquemas de la aplicación. `anon` carece de RPC públicas. La RPC de importación sigue disponible para `authenticated` con su control interno de superadmin. Render mantiene su rol técnico. [Reversión de ACL](revertir_api.sql)
- El ensayo PostgreSQL desechable de cierre y reversión recuperó las ACL originales y dejó la huella de propietarios, funciones y RLS intacta. También se ensayó la transacción completa del calendario con sus correcciones y se ejecutaron los tres pasos de reversión. Se comprobó la huella de los 146 partidos, la identidad de las definiciones y ACL de las tres funciones, sus propietarios y la reactivación de Kiko F11.
- HTTPS real tras el cierre: Render devolvió 200 en salud y 401 en la portada y en la API sin invitación. Supabase devolvió 401 en las siete rutas de tablas comprobadas y en la RPC de resolución. Las peticiones HTTP fueron sin credenciales. La denegación para los roles `anon` y `authenticated` se comprobó también mediante sus privilegios efectivos en PostgreSQL. [Ejecución HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49408773387)
- Las referencias de checkout y subida del respaldo se actualizaron a acciones que declaran Node.js 24. Ambas ejecutaron correctamente una prueba independiente con un artefacto sintético de 192 bytes en un runner estándar. No se repitió el respaldo cifrado para este ensayo. [Ejecución Node.js 24](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49408773387)
- La prueba de once identidades locales tras el cierre rechazó 72 escrituras y 72 lecturas de actas ajenas. Comprobó simultaneidad, once reenvíos sin duplicación y conflicto entre administradores. En preproducción se comprobó que sigue habiendo una cuenta Auth de superadministración y ninguna asignación. La matriz de [nueve campos y dos administradores](../../../docs/certificacion/puesta-en-marcha-privada/dotacion.json) queda preparada. Para certificar las once sesiones reales hace falta aprovisionarlas mediante Supabase Auth con un acceso administrativo autorizado y un canal privado para las invitaciones. Las cuentas de ensayo y sus contraseñas no se escriben directamente en las tablas administradas de Auth.

## Identificadores y reversibilidad

Se comprobaron los 51 IDs y su categoría. Club Calcio Oldenburg Sub-10 usa `u10-ol`, Sherdor Sub-11 Grupo C usa `u11-sh` y Sherdor Infantil Grupo B usa `infantil-sh`. Las fichas históricas de ensayo Infantil A y B se conservan en el archivo de reversión. Así se evita traspasar una ficha histórica a una plantilla que la fuente identifica solo por club y grupo. Los otros Sherdor conservan sus IDs de categoría. No se cambian enfrentamientos ni horas.

El respaldo descargado comprende 67 tablas en cinco esquemas. Los roles globales y la configuración administrada por Supabase permanecen fuera del volcado y fuera de la migración. Storage contiene cero objetos y la transacción no escribe en ese esquema ni en Auth. Los propietarios y políticas RLS se conservan. Se archivan en el mismo proyecto las filas anteriores, las definiciones y ACL afectadas. La cuenta técnica conserva el acceso por SQL y la RPC de importación conserva su verificación de rol.

## Después de una nueva aprobación

`python planificador/preproduccion/certificacion/ensamblar.py` genera la única transacción de correcciones, Kiko y carga de 140, sin conectarse a ninguna base. El SQL aborta ante un proyecto incorrecto, una huella distinta o actividad incompatible. Tras aplicar, vuelve a cotejar el inventario exacto y los nueve campos. Para revertir antes de que haya actividad, usa [la reversión de calendario](revertir.sql), [la reversión de las funciones](revertir_correcciones.sql) y después [la de Kiko](../../../fixes/kiko_serra_revertir_preproduccion.sql). Deja cerrado el acceso directo durante esa reversión. Usa la reversión de ACL únicamente si se aprueba restaurar los permisos anteriores de la API. Si existen nuevas actas o plantillas, los controles detienen la reversión y requieren conciliación.

La carga de los 140 y la publicación oficial permanecen bloqueadas. La integración privada solo se ejecutará tras aprobación expresa de la transacción.

## Resultado de la transacción autorizada

La transacción `d722c42` se aplicó en `xlazediodcplxnkusakb`. La revisión posterior comparó en ambas direcciones las filas de origen y destino, incluidos los horarios, campos, referencias de equipo y cruces. Resultado: 140 partidos, 51 equipos, nueve campos, dos pistas Kiko activas y cero diferencias. Se conservan 146 filas de reversión. Se comprobó que `anon` y `authenticated` carecen de lectura directa y que Render conserva la lectura. Supabase Auth mantiene una cuenta superadmin. No hay fichas de jugadores ni actas registradas.

Render dejó activo `dep-dcg6tjgu01pc73dh586g` con SHA `d722c42b7d1a479fe50a04e5fb213e78a82495f6`. Los registros confirman conexión TLS y marca de preproducción. En el reintento HTTPS posterior al despliegue, Render devolvió 200 en salud y 401 al acceso anónimo. Supabase devolvió 401 en las siete tablas y la RPC ensayadas sin credenciales. [Ejecución HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49408773387/attempts/2)

### Dotación de cuentas

[El asignador](asignar_cuentas.psql) se probó en una copia PostgreSQL con los 140 partidos y once UUID ficticios. Creó nueve asignaciones individuales y dos administradores, conservó la cuenta de superadministración y aceptó el reintento sin duplicados. Rechazó una pista inválida. El script exige identidades ya existentes en Auth. Usa el formato `user_id`, `role`, `pitch_id` del [control de cuentas](../../../docs/certificacion/cierre-definitivo/comprobar-cuentas.psql) y el [esquema de dotación](../../../docs/certificacion/puesta-en-marcha-privada/dotacion.json).

La preproducción alojada sigue con cero operadores, cero administradores generales y cero asignaciones. Los conectores disponibles no permiten crear identidades mediante Auth Admin ni acceder a la invitación privada de Render. La certificación autenticada de las once sesiones queda pendiente de esos accesos autorizados.

La copia cifrada anterior ya descargada se conserva como respaldo de reversión. El secreto temporal de GitHub se puede retirar porque esta transacción y su verificación ya finalizaron y los controles posteriores no dependen de él. El artefacto puede retirarse tras confirmar que la copia privada sigue disponible.
