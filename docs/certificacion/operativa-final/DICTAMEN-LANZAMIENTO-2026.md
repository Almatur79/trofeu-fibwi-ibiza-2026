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
| Navegación Android | Dirección observó que «Clasificación» se partía. La corrección mantiene la etiqueta en una línea. Chromium comprobó ajuste a 320 px y regresión con cinco idiomas y resoluciones. Las dos correcciones quedan en esta rama para revisión, fuera del despliegue activo `dep-dcjg0ld6e07s73cr9c60` (SHA `75c4eee`). |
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

El ensayo anterior en Render con PostgreSQL aislado es una referencia de alojamiento, no una comparación directa de latencias. La nueva apertura no se desplegó, por lo que la certificación combinada con TLS, el proxy externo y la base alojada no se ha ejecutado. [Registro del ensayo](lanzamiento-1500-evidencia.jsonl)

## Ensayo externo con Supabase gestionado

Se creó el proyecto independiente `pewfuuirqfvcxmjezmtr`, cotizado a 0 USD al mes. Se verificó por SQL que tenía cero tablas en `public`. No recibió datos deportivos ni credenciales operativas. El servicio Free de ensayo `srv-dchpsjc0916s73e5mus0` estaba suspendido y usa una imagen que publica únicamente `/healthz` y ejecuta la carga contra PostgreSQL local. Esa imagen no ofrece actas por HTTPS ni conecta con Supabase. El conector disponible permite actualizar variables, pero no configurar el archivo secreto con la CA ni sustituir la imagen de ese servicio por la privada con autenticación. No se conectó el proyecto a Render ni se ejecutó carga contra preproducción. Supabase aceptó pausar el proyecto temporal. En la última consulta aún figuraba como `PAUSING`. Su eliminación definitiva no está disponible en el conector.

Para completar la certificación hace falta habilitar un despliegue de ensayo cerrado con la imagen privada, la CA de Supabase y cuentas ficticias, apuntado exclusivamente a un proyecto desechable. El generador externo debe medir lecturas HTTP 200 y 429, escrituras y reenvíos concurrentes, 5xx, latencia e integridad final. La prueba anterior de PostgreSQL local no acredita esa combinación.

**NO APTO para apertura oficial.** Dirección superó las pruebas físicas y se comprobó la alternativa offline. Sigue sin acreditarse la escritura deportiva bajo carga concurrente a través del proxy externo de Render y Supabase gestionado. El acceso público permaneció cerrado.
