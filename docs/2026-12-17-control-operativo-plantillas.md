# Control operativo de preproducción — 17 de diciembre de 2026

Control de solo lectura posterior a la carga del lote 01 y simplificación de Cuerpo técnico.
Rama autorizada `trabajo/certificacion-interna`; aplicación activa `45d7e799b697524664d1e0c99b41bb5d516eeb4f`, Render `dep-dci1csm1egvs73e59dd0`; Supabase exclusivamente `xlazediodcplxnkusakb`. La rama y el despliegue coincidían en el momento del cotejo. Sin modificaciones SQL ni despliegue en este control.

| Control | Resultado |
|---|---:|
| Equipos / categorías / campos | 53 / 6 / 9 |
| Escudos con imagen y equipación principal | 53 / 53 |
| Partidos programados / total | 145 / 145 |
| Partidos con resultado o penaltis | 0 |
| Eventos públicos y privados / marcadores privados / incidencias de campo | 0 / 0 / 0 / 0 |
| Roles asignados (superadministración / admin / campo) | 1 / 2 / 9 |
| Asignaciones de campo / campos distintos | 9 / 9 |
| Plantillas con jugadores | 16 / 53 |
| Jugadores y técnicos visibles en entorno privado | 209 / 48 |
| Dorsales duplicados dentro del equipo | 0 |
| Coincidencias de nombre mostrado entre jugador y técnico del mismo equipo | 3 (revisar fuente; no implica duplicado de identidad) |

Las huellas completas de equipos, partidos y roles coinciden con el cotejo anterior a la importación. Los recuentos de escudos y camisetas verifican existencia en base de datos, no la calidad visual de cada imagen. La visualización de plantillas se confirmó en HTTPS de escritorio y el organizador confirmó en un iPhone real; el último ajuste del rótulo técnico se verificó en HTTPS de escritorio. 

## Cobertura de plantillas

| Categoría | Cargadas | Pendientes |
|---|---:|---:|
| Sub-9 | 2 | 3 |
| Sub-10 | 1 | 4 |
| Sub-11 | 4 | 10 |
| Sub-12 | 5 | 5 |
| Infantil | 4 | 6 |
| Cadete | 0 | 9 |
| Total | 16 | 37 |

## Operación y cierre

- No confundir la cookie de demostración con la invitación. La demostración devuelve plantillas vacías deliberadamente y bloquea la autenticación; la sesión privada con invitación independiente precede a la de demostración. Si se ha abierto el enlace de demostración, un navegador o pestaña privada independiente permite entrar con la invitación, sin alterar ningún permiso. Nunca compartir la invitación o los códigos en el chat ni en documentos públicos.
- Plan de contingencia ya existente: [procedimiento](certificacion/operativa-final/CONTINGENCIA.md) y [paquete de emergencia](certificacion/operativa-final/Paquete-emergencia.zip). Distribuir a responsables, confirmar suplentes y contactos, y realizar ensayo de escritorio con actas ficticias fuera de los datos oficiales.
- Preparada guía de campo A4 para organización, sin credenciales ni datos de menores. Queda por distribuir a los nueve responsables y confirmar desde sus propios dispositivos el acceso con código personal.
- Mantener pendientes la revisión de superadministración positiva y controles físicos de hora en Incidencias en iOS. Los resultados locales y del ensayo efímero documentados no equivalen a nueva certificación HTTPS del flujo completo en la versión activa.
- La capacidad Free se certificó con reservas; no prometer ausencia de fallos bajo tráfico público real. [Evidencia](certificacion/operativa-final/RENDER-FREE.md).
- Sin cambios en calendario, datos deportivos, roles, cuentas, privacidad ni costes.
