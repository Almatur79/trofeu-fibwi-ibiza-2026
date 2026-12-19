# Auditoría final de apertura

**Dictamen: APTO CON CONDICIONES para una apertura controlada.** La preproducción privada sigue en `c320b50` y la candidata de apertura es `815eb87` en `trabajo/apertura-segura-final`. El modo público nuevo debe superar la comprobación HTTPS de apertura y cierre en Render en la ventana autorizada. El ensayo local de estrés no certifica el aforo externo del nuevo modo público.

[Render activo y referencia de reversión](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjgqsm1egvs73bjjskg) · [Apertura, actuación y reversión](CIERRE-APERTURA-SEGURA.md) · [Resultados reproducibles](auditoria-apertura-evidencia.jsonl)

## Correcciones

| Gravedad | Hallazgo | Resultado |
|---|---|---|
| Grave | El procedimiento anterior suspendía también al personal al cerrar antes del plazo. | Dirección puede abrir o cerrar con su sesión existente. El proceso arranca cerrado y vuelve a arrancar cerrado tras una interrupción. Los operadores, las solicitudes sin invitación y otros orígenes recibieron 403 al accionar el control. Se verificaron cierre con ETag, reapertura autorizada, caducidad y reinicio en TLS local. |
| Grave | Once cuentas iniciando sesión a la vez podían recibir 503 en el carril de ocho conexiones de login. | Se reservaron doce plazas para la dotación existente. El ensayo final confirmó once reautenticaciones y once reenvíos sin duplicar, tras seis escalones de carga. |
| Moderada | WebKit desbordaba la clasificación en uzbeko a 320 px. | Se ensanchó solo la columna de puntos en uzbeko. Pasó el recorrido completo en Chromium y WebKit. [Fallo original](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50554719802) · [Regresión corregida](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50554888709) |

## Carga local con base desechable

Cada sesión simulada generó una petición en diez segundos. La columna «solapadas» mide peticiones simultáneas observadas en el generador. El alojamiento externo no participó. En cada escalón se realizaron once escrituras y once reenvíos, todos HTTP 200. Las lecturas públicas dieron cero 5xx y cero errores de transporte. La pasarela limitó el tráfico a partir de su cuota bajo los picos. 

| Sesiones / peticiones | Solapadas | HTTP 200 / 429 | Lecturas 200 p50 / p95 / p99, ms | Actas p50 / p95 / p99, ms |
|---:|---:|---:|---|---|
| 100 | 1 | 100 / 0 | 1,0 / 8,9 / 24,4 | 102,7 / 333,4 / 353,5 |
| 500 | 4 | 423 / 77 | 0,8 / 3,9 / 12,4 | 119,0 / 197,5 / 239,1 |
| 1.000 | 7 | 413 / 587 | 0,6 / 2,8 / 13,5 | 185,5 / 250,9 / 259,2 |
| 1.500 | 10 | 413 / 1.087 | 0,6 / 2,2 / 8,7 | 149,3 / 251,3 / 274,5 |
| 2.000 | 9 | 414 / 1.586 | 0,6 / 2,1 / 5,7 | 104,9 / 271,8 / 292,0 |
| 3.000 | 30 | 412 / 2.588 | 0,7 / 3,6 / 17,2 | 151,1 / 334,6 / 351,5 |

En el escalón de 3.000, Python y el generador registraron juntos 1,952 s de CPU y un RSS acumulado de 138.084 KiB. El RSS máximo muestreado de la pasarela fue 16.608 KiB. PostgreSQL alcanzó 11 conexiones simultáneas muestreadas en el escalón de 1.500. Estas cifras corresponden al contenedor local. El ensayo TLS de caché fría admitió 29 de 72 lecturas iniciales y devolvió 43 HTTP 429 con Retry-After. La lectura posterior se recuperó. La comparación directa contra Python, fuera de la arquitectura desplegada, agotó los descriptores del generador y el carril del servidor. Se excluyó esa tanda de la capacidad de la pasarela.

El [ensayo Render + Supabase gestionado previo](DICTAMEN-LANZAMIENTO-2026.md) registró 3.000 lecturas en 60,1 s, cero 5xx y acta más lenta de 20,14 s con el modo privado. Los recursos de aquel ensayo están desactivados y el servicio temporal sigue vinculado a otra rama. Por tanto, en esta revisión se ensayó la apertura con TLS local y PostgreSQL desechable. Rendimiento de apertura HTTPS real, reinicio de Render y agotamiento del pooler alojado quedan fuera del resultado. No hay un aforo externo validado para 2.000 ni 3.000 personas. Los tiempos de arranque y las esperas observadas de la cuenta gratuita siguen siendo un riesgo. Mantener el plan vigente, anticipar la comprobación de cada jornada y usar el paquete offline ante interrupciones. No se cotizó ni contrató una ampliación.

## Matriz funcional y de seguridad

| Función o control | Medio | Resultado y alcance |
|---|---|---|
| Inicio, Mi Trofeu, calendario, resultados y filtros | Chromium y WebKit automatizados | Recorridos con el frontend real, 145 partidos de fixture y cinco idiomas. Filtro por equipo, fecha por agrupación, campo y enlace de mapa. URLs externas comprobadas como destinos del enlace; disponibilidad de cada proveedor externo sin verificar. |
| Equipos, ficha, favoritos, equipaciones y plantilla vacía | Chromium y WebKit automatizados | Se abrió ficha desde un partido y se conservó el favorito al recargar. Vista sin jugadores funciona. Subida y retirada ficticia de equipaciones verificadas en PostgreSQL por el panel de integración. El ensayo de navegador usa API simulada. |
| Clasificaciones, grupos y eliminatorias | Chromium y WebKit automatizados; PostgreSQL real desechable | Cinco tamaños y rotación simulada para tablas y cruces. Simulacro completo de 145 partidos en cada rama A/B/C de Sub-11, once grupos, finales y consolaciones con verificador independiente. Rectificación y bloqueo de dependencias comprobados. |
| Campos de juego, turismo y patrocinio | Chromium y WebKit en recorridos; Chromium editorial | Directorio de campos y turismo visibles. Prueba editorial comprobó seis bloques, 22 logos y tres imágenes. |
| Quiz, idiomas y gestión de la copia | Chromium automatizado y Node | Cinco preguntas, puntuación conservada al recargar, cambio entre idiomas, regreso tras 429 y conservación de copia ante pérdida de conexión. El rediseño del Quiz permanece independiente. |
| Operador y Dirección | TLS loopback con PostgreSQL real y Auth simulado | Lectura propia autorizada, 72 lecturas y 72 escrituras ajenas denegadas, Dirección puede consultar ambos ámbitos. Sesión cerrada rechazada; hubo reautenticación de las once cuentas de ensayo. La prueba HTTPS anterior sobre el servicio real conserva evidencia del operador. |
| Goles, tarjetas, cierre y correcciones | Ensayo aislado de API y Chromium | Once goles y nueve tarjetas en nueve actas; reenvío idempotente, conflicto entre administradores y rectificación. En Chromium se perdió una respuesta, la operación quedó pendiente y se reenvió con la misma clave. Se comprobaron los goles del acta. No se encontró una pantalla pública independiente de goleadores en la candidata. |
| Premios y ganadores | PostgreSQL desechable, Chromium y validación física anterior | 290 votos y seis ganadores ficticios por rama. Regresión de selección, CSV e impresión. Dirección validó la impresión en iPhone en `c320b50` y el código de impresión se conservó. |
| Estadísticas y contenido editorial privado | Evidencias anteriores y comprobación de aislamiento | El acceso público sigue denegado. No se volvió a recorrer la edición de estadísticas y contenidos con una sesión real de Dirección en la nueva candidata. |
| Inicio de sesión, accesos directos y móviles físicos | Chromium y WebKit; iPhone y Android anteriores | Desbordamiento WebKit corregido. No se verificó un acceso directo añadido a la pantalla de inicio en un dispositivo real con la nueva candidata. |
| Acceso directo y privacidad | Metadatos Supabase de solo lectura y pruebas de pasarela | RLS activa en las cuatro tablas sensibles consultadas. Acceso directo de lector anónimo a partidos y plantillas denegado, y lectura de técnicos y votos denegada para autenticados directos. La copia pública filtra los campos y las plantillas permanecen en off. |
| Dependencias y revisión de seguridad | pip-audit y detector de carreras en Go | Trece dependencias Python analizadas sin avisos conocidos. Se conservó la configuración de credenciales y se probó la restricción de origen y rol del interruptor. Auditoría histórica de Go disponible; no hay una nueva certificación integral de CVE del binario que construya Render. |

## Datos, copias y preparación diaria

El inventario vigente, comprobado en solo lectura, contiene 145 partidos, 53 equipos, seis categorías, once grupos, nueve campos y nueve asignaciones. Hay cero eventos y votos de ensayo en Supabase. Los 33 equipos pendientes por categoría siguen siendo los del [listado vigente](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/5a548b9/docs/certificacion/operativa-final/CIERRE-DESPLIEGUE-PRIVADO.md#cobertura-de-plantillas). La lectura de plantillas consulta las tablas al pedir la ficha. Incorporar registros autorizados no exige reconstruir la aplicación.

Se restauraron 30 tablas de una copia local con datos ficticios, incluidos votos y ganadores. Otra restauración cotejó 13 tablas centradas en actas, correcciones, roles y asignaciones. Se verificaron cinco huellas SHA-256 del paquete de emergencia. Estos ensayos verifican el procedimiento. La copia privada del organizador se conserva bajo su custodia y no se volvió a descifrar en esta sesión.

Antes de cada jornada, abrir el servicio con diez minutos de margen, verificar salud, calendario con fecha de actualización, perfil de Dirección y lectura del acta propia. Si aparece 429 conservar la copia y esperar Retry-After. Ante 503 persistente o caída de red, usar el calendario offline y folios de acta. Conciliar identificadores antes de reenviar. [Contingencia](CONTINGENCIA.md) · [Paquete offline](Paquete-emergencia.zip)

## Intervenciones de Dirección

1. Facilitar y verificar las plantillas pendientes y aprobar, por separado, qué registros podrán mostrarse.
2. Autorizar destino, ventana y fecha de cierre. Desplegar primero en cerrado y verificar HTTPS de la imagen exacta. Después, probar la apertura y el cierre desde una red externa, con un espectador, un operador y Dirección. Conservar `c320b50` para volver a privado.
3. En la nueva candidata, revisar en un dispositivo físico la clasificación estrecha corregida y el acceso desde un icono de inicio si se va a distribuir. La impresión de Premios ya está validada.
