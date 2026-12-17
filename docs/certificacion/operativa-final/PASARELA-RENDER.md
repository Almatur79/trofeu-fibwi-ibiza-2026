# Pasarela privada en Render

El servicio existente arranca la aplicación Python en una dirección y puerto de loopback y expone la pasarela Go. La pasarela exige una cookie de invitación firmada antes de entregar el calendario, incluso con la caché caliente. El backend sigue validando Host, Origin, invitación, sesión y permisos deportivos. La caché permanece en memoria durante dos segundos, comprime la respuesta y se invalida con escrituras deportivas aceptadas. Las lecturas de calendario pueden compartir una actualización de caché y carecen de acceso directo a la cola deportiva. Las solicitudes que sí llegan a Python usan cupos separados para navegación, inicio de sesión y operaciones con sesión. La CPU, la red y la infraestructura subyacentes siguen siendo compartidas.

La consulta de salud confirmó la pasarela mediante su cabecera y atraviesa el backend. Durante el despliegue Render registró el comienzo del proceso a las 06:51:50 UTC, la conexión TLS y la identidad de la base se validaron a las 06:51:51, y el despliegue quedó activo a las 06:51:56. Este intervalo corresponde a la inicialización de una nueva instancia durante un despliegue. El despertar posterior a inactividad del plan gratuito requiere un ensayo aparte, en una ventana sin actas abiertas.

Punto de restauración `trofeu-restauracion-antes-pasarela`, despliegue anterior `dep-dchigcivcj2c73c3mbs0`. La actualización carece de migraciones. Si la pasarela produce errores de acceso o de acta, detener el ensayo, activar el protocolo offline si afecta a la competición y evaluar el rollback en Render. El servidor directo anterior mantiene el defecto de saturación, de modo que el rollback por sí solo no autoriza la publicación.

## Comprobaciones físicas de Dirección

1. **Antes de la jornada**, abrir la preproducción privada desde la red del campo con margen suficiente. Comprobar la pantalla de invitación, el acceso con código, el calendario y el panel de un operador. Anotar cuánto tarda el primer acceso y si hubo reintentos. Para medir despertar desde inactividad, realizar el primer intento después de una inactividad natural confirmada en Render.
2. **iPhone Safari y Android Chrome**. Abrir Incidencias, recorrer ambos controles de hora con teclado abierto y cerrado, y volver al acta propia. Comprobar que se conserva el partido seleccionado al cambiar filtros o idioma. Mantener el calendario y las actas de preproducción libres de cambios de ensayo.
3. **Windows y macOS con superadministración**. Descargar la plantilla Excel, comprobar su apertura y localizar los dos equipos nuevos de AD Penya Independent. Abrir el control de escudos y verificar el equipo, la previsualización si existe y la ausencia de esa operación para el operador. Usar una copia desechable si se requiere probar una importación o guardar una imagen ficticia.
4. **Sin conexión**. Probar en la copia de ensayo con un partido ficticio. Desconectar antes de un envío y repetir con respuesta perdida. Tras reconectar o volver a entrar, cotejar el acta y comprobar que la operación conserva su identificador y aparece una sola vez. Si el acta oficial queda en estado dudoso, usar el folio numerado.
5. **Ensayo en papel**. Dirección anuncia modo manual, cada campo confirma y registra un partido ficticio con un folio único. Competición marca folios ya registrados, pendientes y discrepantes. Conciliar en una copia, firmar la relación y conservar el respaldo. [Procedimiento completo](CONTINGENCIA.md) · [Paquete imprimible](Paquete-emergencia.zip)

La sonda alojada tiene un máximo de cuatro lecturas invitadas por segundo y se detiene ante errores o degradación sostenida. Sin un secreto de invitación solo ejecuta solicitudes que deben ser rechazadas, una por segundo. La comprobación de actas con escrituras y los niveles de concurrencia altos corresponden a un entorno desechable. La ausencia de fallos a baja tasa no certifica la capacidad máxima del servicio.

## Resultado alojado

- Render desplegó `612fd751376cf663f313dba494378b614094b622` como `dep-dchocipksfps739ts4h0`.
- La sonda HTTPS observó la cabecera de la pasarela y obtuvo un primer resultado de salud en 232 ms. Durante 60 segundos, las 60 peticiones anónimas al calendario se rechazaron correctamente. El p95 de denegación fue 703,3 ms. El entorno de Actions no proporcionó invitación de prueba utilizable para esta ejecución. Se registraron cero controles operativos autenticados. [Ejecución](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49995638473/job/154109500006)
- Después del despliegue, una consulta de solo lectura confirmó 145 partidos, 53 equipos, 12 cuentas, nueve asignaciones, cero eventos y cero partidos con actividad. Huella del calendario `1e6ab86642500a3d7508788b5862963d`.
- Pasaron cinco pruebas Go con detector de carreras, incluida la denegación con caché caliente y la invalidación, y 33 regresiones Python. El paquete offline pasó los cinco controles SHA-256 y un cotejo de ID, fecha y hora de las 145 filas.
- Queda pendiente la sonda invitada y la comprobación operativa al mismo tiempo, el despertar natural del plan gratuito y el acceso positivo de superadministración. Para la sonda se puede reutilizar la entrada GPG protegida anterior si sigue disponible o aportar en el entorno de Actions una invitación en `TROFEU_GATEWAY_TEST_INVITATION` y un código de operador en `TROFEU_GATEWAY_TEST_CODE`. Retirar los secretos de prueba tras el cierre.

## Comprobación adicional de sincronización

Se ejecutó la pasarela privada real con el servidor Python y PostgreSQL desechable del inventario de 145 partidos. Tras cada uno de los diez resultados ficticios de Sub-9, una lectura inmediata a través de la caché devolvió el cambio. Al cerrar el grupo coinciden el orden final y los participantes de las dos semifinales. Un reenvío con revisión antigua devolvió HTTP 409 y conservó la misma respuesta deportiva. La caché caliente siguió denegando la lectura sin invitación. El filtro de plantillas permitió descargar el Excel a superadministración y devolvió 403 al operador. Todas estas identidades eran simuladas. [Evidencia local](cache-sincronizacion.json)

Reproducción con los binarios PostgreSQL en PATH, las dependencias Python del proyecto y la pasarela compilada. Ejecutar `TROFEU_CERT_CACHE=1 TROFEU_CERT_PASARELA=/ruta/a/pasarela bash docs/certificacion/calendario-145/ensayar.sh`. El escenario usa loopback y una base efímera. No carga datos en preproducción.

El entorno `cuentas-preproduccion` sigue restringido a `trabajo/certificacion-interna`. GitHub deniega al conector la enumeración de secretos y el artefacto GPG previo ya no está disponible. La última sonda alojada registró cero controles autenticados. Hasta habilitar de nuevo solo la invitación y el código de un operador, la certificación alojada bajo carga sigue bloqueada. Para la comprobación positiva alojada de superadministración, Dirección utiliza su cuenta existente directamente en la aplicación privada.

## Sonda autenticada del 17 de diciembre

La primera ejecución autenticó la cuenta, pero se detuvo porque la sonda esperaba un operador con un solo campo. El servicio registró el arranque de una nueva instancia a las 07:52:58 UTC, dentro de esa primera petición de salud de 12,425 s. La conexión TLS a la base quedó establecida a las 07:52:59 UTC. Se observó el arranque de proceso durante la petición. El motivo de la sustitución de instancia queda sin confirmar. [Primera ejecución](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49996751438/job/154139010909)

La sonda corregida verificó la identidad y el perfil real de administración general, con acceso a los nueve campos. Comparó los 145 partidos y los 53 equipos con la referencia antes y después, verificó la denegación sin invitación y el rechazo de la sesión cerrada. La primera petición de salud tardó 217,2 ms. Todas las peticiones del ensayo siguiente se completaron. [Ejecución autenticada](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50004863173/job/154139726997)

| Lecturas por segundo | Duración | Consultas al calendario | p95 calendario | Lecturas de acta | Máximo acta |
|---:|---:|---:|---:|---:|---:|
| 1 | 15 s | 15 | 252,4 ms | 3 | 427,6 ms |
| 2 | 20 s | 40 | 344,4 ms | 4 | 744,5 ms |
| 4 | 60 s | 240 | 311,6 ms | 12 | 505,1 ms |

La sonda alojada fue de solo lectura y no alcanzó saturación. Queda pendiente comprobar en este despliegue el aislamiento bajo carga con un operador y verificar superadministración alojada con su cuenta existente. La prioridad efectiva de escrituras durante una saturación real de Render y la recuperación posterior no están certificadas. Las escrituras, reenvíos y sincronización de caché se probaron en la copia desechable. Dictamen operativo para depender exclusivamente de la aplicación durante el torneo: **NO APTO** con la evidencia actual.

## Operador real y escrituras sostenidas aisladas

La segunda ejecución autenticada de Render usó un operador real con un solo campo. Completó las 295 consultas al calendario y 19 lecturas de su acta, denegó el acta ajena y rechazó la sesión cerrada. En el tramo de 60 s hubo 240 lecturas del calendario (p95 de 371,3 ms) y 12 del acta (máximo de 639 ms). El cotejo previo y posterior mantuvo los 145 partidos y los 53 equipos. [Render HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50004863173/attempts/2)

El ejecutor estándar de GitHub Actions del repositorio público levantó la pasarela y PostgreSQL desechable en loopback sin secretos. En 60 s completó 60.000 lecturas en tandas de 500, once escrituras simultáneas y once reenvíos con el mismo identificador mientras seguía la carga. El máximo de las operaciones deportivas medidas fue 609,6 ms. Después comprobó once reenvíos con sesiones nuevas y verificó en PostgreSQL once goles, nueve tarjetas, nueve actas cerradas y un conflicto de revisión 409. Se rechazaron 72 lecturas y 72 escrituras de campo ajeno. La restauración cotejó 13 tablas por recuento y huella. En el panel aislado se comprobó superadministración con una identidad ficticia para asignaciones, incidencias y sustitución de equipación. [GitHub Actions](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50007021665/job/154146921519)

Las tandas de 500 comprueban concurrencia en el ejecutor. El resultado no mide 500 dispositivos en Render ni acredita escrituras después de saturar ese proveedor. Queda pendiente el acceso positivo de la cuenta real de superadministración en Render. Sigue vigente el bloqueo de publicación.

## Copia pública con renovación en segundo plano

La versión candidata entrega la última copia de resultados inmediatamente mientras una sola consulta la renueva en segundo plano, como máximo una vez cada cinco segundos. Una interrupción temporal conserva la copia anterior hasta 60 segundos. Después responde 503 con Retry-After. La invitación se comprueba incluso si ya hay una copia válida. Esta versión no está desplegada en Render. El despliegue privado que seguía activo al verificar fue `dep-dchogg3l550s73e89cd0`.

Pasaron seis pruebas Go con detector de carreras, repetidas diez veces, y dos pruebas de recuperación de eventos en navegador. Una prueba bloqueó deliberadamente la fuente de la copia pública. Quinientas lecturas y una petición a la ruta de actas completaron sin esperar la actualización. Se verificaron también el retorno a la normalidad, la expiración y el intervalo entre reintentos.

El contenedor preparado para Render pasó el ensayo con PostgreSQL local y sin red externa. Por la **misma pasarela** completó 56.000 lecturas HTTP 200 en tandas de 500 durante 60 segundos, once escrituras iniciales y once reenvíos durante la carga. La operación más lenta tardó 676,6 ms. Cotejó once goles y nueve tarjetas sin duplicados, cerró nueve actas, rechazó un conflicto con HTTP 409 y restauró trece tablas por huella y recuento. El puerto del contenedor respondió HTTP 204 a salud y HTTP 404 al calendario. El entorno Docker aceptó los argumentos de límite de CPU y RAM, pero su cgroup efectivo reportó dos CPU y 8 GiB. Por tanto, las métricas no certifican el tamaño de instancia de Render.

[Configuración del servicio desechable](../../../planificador/preproduccion/render/ensayo/README.md). El conector permite ver el servicio existente, pero no ofrece saldo de cuota ni tiene un espacio seleccionado para aprovisionar otro servicio. No se repitió GitHub Actions y no se creó otro servicio ni se escribió en Supabase.
