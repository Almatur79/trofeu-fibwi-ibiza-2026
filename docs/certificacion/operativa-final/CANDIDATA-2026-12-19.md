# Candidata privada · Mi Trofeu y Quiz Challenge

Preproducción `dep-dcj3htgu01pc73b48u10`, código `5cca92c5bfc728c8b89821c14668be0804e53088`. Restauración inmediata en Render al despliegue `dep-dcj2r1q9lscs739hue40`. La reversión del código no requiere restaurar ni editar Supabase. Las huellas de calendario, resultados y plantillas coinciden con la comprobación anterior. Se mantienen 145 partidos, 53 equipos, 251 jugadores, 61 técnicos y cero eventos o premios de ensayo.

## Transporte y rendimiento

Con el mismo binario y una fuente HTTP reproducible, `runuser` dejó el límite blando en 1.024 descriptores. De 2.000 intentos, 982 dieron `connect:EMFILE` antes de enviar HTTP y 1.018 obtuvieron 200. Al elevar el límite blando del generador a 8.192, respondieron 2.000 de 2.000. El ensayo anterior había registrado 983 errores genéricos con solapamiento máximo de 1.018. Se corrigió el arnés desechable para respetar el límite duro e informar de la fase y el errno. El límite de la aplicación permanece intacto.

Con el inventario oficial, la prueba actual completó 100, 500, 1.000 y 2.000 lecturas por escalón. En los cuatro escalones se completaron las once operaciones de acta. Al mayor escalón, p95 de lectura 905,6 ms y acta máxima 529,9 ms. En la evidencia histórica comparable, las 2.000 lecturas también habían terminado en HTTP 200, con p95 1.526,7 ms y acta máxima 228,3 ms. Son mediciones locales en ejecuciones diferentes. [Datos actuales](integracion-2026-12-19-pruebas.jsonl) · [Histórico](postgresql-y-carga.txt).

## Saturación en Render

Servicio Free de ensayo `srv-dchpsjc0916s73e5mus0`, despliegue `dep-dcj3i1uc6qcc73a738g0` del mismo SHA. Durante 60 segundos: 3.000 lecturas, 2.343 HTTP 200, 657 HTTP 429 previstos por el límite de la pasarela y cero fallos de transporte. Pasaron 11 escrituras, 11 reenvíos durante la carga y 11 comprobaciones posteriores. Máximo de acta: 7.303,7 ms. La tanda histórica comparable dio 2.352 HTTP 200, 648 HTTP 429 y máximo de acta 7.106 ms. Es una medición en la instancia gratuita de Render mediante loopback, con PostgreSQL desechable y sin utilizar Supabase operativo. No mide la concurrencia del proxy HTTPS externo ni la latencia hacia Supabase en saturación.

El ensayo comprobó 72 denegaciones de lectura y 72 de escritura de campo ajeno, 11 sesiones caducadas, 11 reenvíos tras autenticación, nueve actas cerradas y un conflicto de revisión. Cotejó 13 tablas restauradas por huella y recuento. El flujo de escrituras bajo carga terminó con código 0. La comprobación de sincronización cerró diez resultados de grupo, actualizó dos semifinales, rechazó una revisión antigua y volvió a comprobar la privacidad de plantillas y escudos. Ambos ensayos terminaron con código 0. El servicio temporal quedó suspendido. [Registros del servicio de ensayo](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/logs).

## Integración y comprobaciones

- Mi Trofeu conserva favoritos y datos del marcador certificado. El Quiz carga el banco solo al abrir el reto y guarda el resultado local en el navegador. El Quiz no abre sesiones ni realiza escrituras en el servidor. Su puntuación local no sirve para premios competitivos.
- Las pruebas JavaScript completaron 140 casos. Chromium comprobó los cinco idiomas y anchos de 320, 390, 820, 844 y 1.440 px, orientación apaisada, carga diferida y puntuación persistente.
- El simulacro cubrió las tres ramas de 145 partidos, 290 votos y seis confirmaciones por rama, idempotencia, nueve operadores y dos administradores. La restauración desechable cotejó trece tablas.
- El paquete de emergencia pasó la prueba de extracción y las cinco huellas SHA-256 del manifiesto. Mantener una copia de [Paquete de emergencia](Paquete-emergencia.zip) por instalación y recurrir al [protocolo de contingencia](CONTINGENCIA.md) si falla el enlace.
- [Verificación HTTPS y WebKit aprobada](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50462790105). El WebKit automatizado no equivale a Safari en un iPhone físico.

## Dictamen

Candidata técnica validada en preproducción privada para las pruebas físicas de Dirección. La prueba de saturación conserva las garantías en el entorno aislado descrito. El lanzamiento oficial requiere la autorización de Dirección.

## Comprobaciones físicas para Dirección

1. Desde Safari en iPhone, entrar con la invitación habitual, abrir Mi Trofeu, marcar un favorito y reabrir el sitio. Confirmar que sigue marcado y que la vista no se corta al girar el teléfono.
2. En un teléfono Android, abrir el Quiz, contestar las cinco preguntas y volver a abrirlo. Cambiar de idioma y confirmar que se conserva la puntuación y que el calendario sigue abriendo.
3. En escritorio, entrar como Dirección, consultar Premios y abrir la vista de impresión. En uno de los teléfonos, iniciar sesión como operador y comprobar que aparecen los partidos de su campo. No registrar actas ni votos de ensayo en la base operativa.
4. Tener el paquete descargado antes de llegar al campo y abrir el PDF del calendario y una hoja de acta sin conexión.

[Preproducción privada](https://trofeu-ibiza-preproduccion.onrender.com)

## Cierre por HTTPS externo

| Comprobación | Resultado |
|---|---|
| Proxy HTTPS y Supabase real de preproducción | 295 lecturas de calendario correctas en escalones de 1, 2 y 4 por segundo, durante 15, 20 y 60 segundos. p95 de 516,0, 176,3 y 178,3 ms, respectivamente. Pasaron 19 lecturas autenticadas del acta propia durante la carga. Máximo de lectura operativa 439,6 ms. Campo ajeno y sesión cerrada rechazados. |
| Recuperación tras 429 | Chromium y WebKit conservaron la última copia y esperaron los 45 segundos del encabezado de ensayo. El siguiente 200 recuperó el estado de conexión. Prueba automatizada sobre la página completa. |
| Disponibilidad y reactivación | La sonda exterior no registró 503. Los registros de aplicación consultados desde el despliegue no devolvieron líneas con 503. El primer health exterior tardó 14.462,8 ms después de un intervalo sin lecturas de calendario observadas y coincide con un cambio de instancia de Render. Fue una reactivación observada, no un apagado forzado ni una medida continua de disponibilidad. |
| Datos operativos | 145 partidos, 53 equipos, 251 jugadores y 61 técnicos. Las huellas de partidos, jugadores y técnicos permanecen iguales. Cero eventos y votos de ensayo. El ensayo HTTPS fue de solo lectura deportiva. |
| Acta más lenta | En Render aislado, 7.303,7 ms bajo el límite de lecturas, frente a 7.106 ms históricos. El guardado adquiere el bloqueo de la fila de revisión, recalcula el estado y revisa cruces programados con una sentencia por cruce. Agrupar las sentencias podría acortar la sección crítica. No se midió cuánto del máximo de 7,3 s correspondió a cada fase. Mantener el código certificado y la serialización que protege la revisión y el historial. |

[Evidencia externa de carga](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50470700773) · [Regresión 429, WebKit y editorial](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50470781583) · [Protocolo definitivo de lanzamiento](PROTOCOLO-LANZAMIENTO-2026.md)

Versión congelada en `trofeu-2026-candidata-final`, apuntando al SHA desplegado. Quedan la validación en dispositivos físicos y la autorización expresa de Dirección. Los resultados prueban lecturas HTTPS sobre la arquitectura real y escrituras saturadas sobre la infraestructura de Render con PostgreSQL aislado. No certifican escrituras simultáneas sobre Supabase real bajo saturación externa.
