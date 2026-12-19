# Dictamen único para el lanzamiento · Trofeu fibwi Ibiza 2026

**Punto de recuperación**: SHA `5cca92c5bfc728c8b89821c14668be0804e53088`, Render `dep-dcj3htgu01pc73b48u10`, etiqueta `trofeu-2026-candidata-final`. Se comprobó que seguía activo. No se promovió un despliegue nuevo, no se cambió `main` y no se alteraron datos oficiales.

## Evidencias recuperadas

| Área | Resultado y alcance |
|---|---|
| Premios con Dirección | [HTTPS en el servicio privado](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50458290591) completado con `admin` y `field_operator`. Incluye rechazo en demostración y sin invitación. La evidencia corresponde al servicio existente, no a una nueva imagen de apertura. |
| Apertura | La rama `trabajo/apertura-publica-controlada` ya aportaba los controles necesarios. [CI 50521122740](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50521122740) aprobó la pasarela y el simulacro PostgreSQL cerrado y abierto con datos ficticios. Se verificaron privacidad, filtros de plantillas, calendario y sincronización. No se abrió la web operativa. |
| Regresión de la candidata privada | [WebKit, editorial y 429](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50470781583) y [carga HTTPS de solo lectura](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50470700773). |
| Datos oficiales | 145 partidos, 53 equipos, 251 jugadores, 61 técnicos, 0 eventos y 0 votos. Huella del calendario `ecd9efd427047a221503619821d80934`, igual a la anterior. |
| Recuperación | [Contingencia](CONTINGENCIA.md), [paquete de emergencia](Paquete-emergencia.zip) y evidencia anterior de restauración. |

Cambios de lanzamiento: activar una lista pública de lectura únicamente por interruptor explícito. Mantener `TROFEU_PUBLIC_VIEW=off` y `TROFEU_PUBLIC_SQUADS=off` antes de que Dirección autorice la apertura. La receta de un Supabase nuevo no pertenece a esta ruta. Las altas de plantillas quedan fuera de la vista pública mientras no haya autorización específica.

## Orden de publicación y reversión

1. Confirmar respaldo, restauración y disponibilidad del servicio. Registrar SHA de candidata y SHA privado anterior. Mantener ambos interruptores apagados.
2. Con autorización, preparar el despliegue de esta rama **cerrado**. Comprobar HTTPS, inventario, Dirección y un operador. Comprobar denegaciones sobre Premios, actas, plantillas y operaciones de organización para una sesión sin invitación.
3. En una ventana aprobada, habilitar únicamente `TROFEU_PUBLIC_VIEW=on`. Abrir desde red externa y verificar portada, calendario y resultados sin cookies. Repetir las denegaciones de organización y comprobar que el operador solo ve su campo.
4. Si falla salud, integridad o permisos, devolver ambos interruptores a `off` y restaurar el despliegue privado. Verificar de nuevo el rechazo anónimo y el acceso legítimo. No restaurar la base activa para hacer una reversión de código. Si hay actas ambiguas, conciliar folios sin duplicar operaciones.

## Validación física y continuidad sin conexión

| Comprobación | Evidencia y alcance |
|---|---|
| iPhone y Android | Dirección confirma que superaron las pruebas físicas, incluido el acceso de operador restringido a su campo. En iPhone consta además la vista de impresión de Premios con las seis categorías. |
| Aviso inicial | Dirección observó que el marcador recuperaba la conexión. La prueba Chromium inyectó un HTTP 503 en la primera lectura y verificó la recuperación automática. El código anterior anunciaba que conservaba la última copia incluso antes de la primera descarga correcta. La corrección distingue ambos casos y el test conserva la cobertura de HTTP 429 y Retry-After. El proxy de salida de Codex devolvió HTTP 403 al abrir el túnel hacia Render y la consulta de registros de peticiones no devolvió entradas. La causa real en el dispositivo queda sin atribuir. |
| Navegación Android | Dirección observó que «Clasificación» se partía. La corrección mantiene la etiqueta en una línea. Chromium comprobó ajuste a 320 px y regresión con cinco idiomas y resoluciones. Las dos correcciones se integraron en la candidata de ensayo, fuera del despliegue privado activo `dep-dcjg0ld6e07s73cr9c60` (SHA `75c4eee`). |
| Calendario de la web sin red | Chromium mantuvo visibles los partidos tras desconectar una pestaña ya cargada y se recuperó al reconectar. Una recarga completa sin red falló. Esta comprobación automatizada no equivale a una nueva prueba física. |
| Calendario de emergencia sin red | ZIP y cinco huellas SHA-256 comprobados. PDF local de nueve páginas, tres jornadas y 145 filas cotejadas por identificador y hora. XLSX cotejado por ID, día, hora, sede, campo, categoría, fase y ambos equipos u orígenes para las 145 filas. Guardar el PDF de [Paquete-emergencia.zip](Paquete-emergencia.zip) en Archivos o Descargas antes de salir al campo para poder abrirlo en modo avión. |

Reproducción de la prueba de navegador con datos aislados. Ejecutar `python tests/quiz-integracion-browser.py` y `python tests/premios_browser.py`.

## Resultado de carga para 1.500 espectadores

Misma pasarela en modo público con plantillas cerradas, en un contenedor sin red externa, PostgreSQL desechable y el inventario oficial como estructura. Tres tandas de 1.500 peticiones repartidas en 30 segundos, equivalentes a una consulta por espectador cada 30 segundos. No son 1.500 conexiones TLS simultáneas. Nueve operadores con sesión y dos administradores escribieron por el mismo proxy.

| Métrica | Resultado |
|---|---:|
| Lecturas | 4.500 |
| HTTP 200 | 3.622 |
| HTTP 429 del límite | 878 |
| HTTP 5xx o fallos de transporte | 0 |
| Operaciones iniciales y reenvíos durante la carga | 11 + 11, todos confirmados |
| Acta más lenta en el entorno aislado | 261,9 ms |
| Verificación posterior y recuperación | 11 confirmaciones, nueve actas cerradas, 72 rechazos de lectura ajena y 72 de escritura ajena; 13 tablas restauradas y cotejadas por huella y recuento |

Este ensayo es una referencia separada. La prueba posterior por HTTPS con Supabase gestionado se documenta a continuación. [Registro del ensayo](lanzamiento-1500-evidencia.jsonl)

## Ensayo externo con Supabase gestionado

Se reactivó el proyecto temporal, cotizado a 0 USD al mes, y se cargaron 145 partidos, 53 equipos con nombres ficticios, nueve campos y once cuentas ficticias. La imagen de ensayo se conectó exclusivamente a ese proyecto por TLS con verificación de CA y de identidad. Las solicitudes cruzaron la URL HTTPS externa del servicio Free de Render. El generador salió de la misma instancia de ensayo. El acceso sin invitación obtuvo HTTP 401 y los nueve operadores recibieron HTTP 403 al consultar el acta de otro campo.

| Comprobación | Resultado medido |
|---|---:|
| Perfil de carga | 1.500 consultas cada 30 segundos, dos tandas |
| Duración | 60,1 s |
| Lecturas | 3.000 |
| HTTP 200 | 1.648 |
| HTTP 429 controlados | 1.352 |
| HTTP 5xx o errores de transporte en la tanda válida | 0 |
| Operaciones concurrentes y reenvíos | 11 + 11, todos confirmados |
| Confirmación más lenta | 20.141,3 ms |
| Verificación por consulta directa a Supabase | 9 actas cerradas, 11 goles, 11 eventos, 11 identificadores únicos y 11 autores |
| Transferencia computada por el generador, con reserva por respuesta | 19.767.599 bytes |

[Despliegue de carga en Render, `f121468`](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/deploys/dep-dcjgilqfngtc73doj0rg). El perfil representa 50 lecturas por segundo y 1.500 espectadores con refresco de 30 segundos. No equivale a 1.500 conexiones TLS simultáneas. Las lecturas limitadas recibieron HTTP 429 y la regresión Chromium confirma el uso de Retry-After.

Las comprobaciones previas detectaron el certificado oculto por el montaje de Render, el estado del calendario ficticio sin activar, respuestas HEAD 501 y una lectura 503 coincidente con el cambio de instancia. Se corrigió el arranque, la semilla y el tratamiento de HEAD. El generador esperó a confirmar el SHA por HTTPS antes de empezar. Un primer intento de carga registró once escrituras en Supabase y terminó con un timeout en el cliente. La repetición reutilizó conexiones HTTPS y sí completó las lecturas, escrituras, reenvíos y cierres. Los resultados de la repetición no excluyen la posibilidad de arranques lentos en el plan gratuito.

Dado que la confirmación más lenta superó por 141,3 ms los 20 segundos del navegador, la candidata amplía a 30 segundos la espera de envío y reenvío del acta. La operación permanece pendiente hasta que el servidor la confirma. Se verificaron las regresiones de identificación, deduplicación, reenvío, caducidad y conflicto, más Chromium para los cinco idiomas, navegación, calendario sin red, recuperación ante 429 y Premios. La extensión del plazo no cambió el servidor ni requirió repetir la carga validada.

La lectura de preproducción antes y después devolvió 145 partidos, 53 equipos, nueve asignaciones y cero eventos. La huella de ID, fecha, campo, participantes y dependencias permaneció en `fcf4dbaa4dbdd0960b2097db4a42c8aa`. La carga nunca se dirigió a esa base.

La candidata `6717656b762b5bd315cdb09543e5feccaf0cb97c` superó la verificación HTTPS posterior en Render. El servidor entregó el SHA exacto, la pantalla con los dos ajustes visuales y el plazo de 30 segundos. Sin invitación devolvió HTTP 401. El inventario ficticio seguía en 145 partidos y 53 equipos. [Despliegue de la candidata final](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/deploys/dep-dcjgkcgm7kps73a5phb0)

Una vez terminadas las pruebas, se suspendió el servicio de ensayo y se verificó que su configuración quedó sin variables. Se solicitó y se aceptó la pausa de Supabase temporal. El servicio privado de preproducción sigue en `75c4eee`, despliegue `dep-dcjg0ld6e07s73cr9c60`. Se mantiene el punto de recuperación `5cca92c5`.

**APTO para lanzamiento en el perfil certificado de 1.500 espectadores con refresco escalonado.** La apertura oficial requiere autorización expresa de Dirección. Este cierre no activó el acceso público ni desplegó la candidata sobre la instancia privada operativa.
