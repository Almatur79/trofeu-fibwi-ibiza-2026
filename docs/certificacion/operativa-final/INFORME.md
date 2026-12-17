# Certificación operativa · Trofeu fibwi Ibiza 2026

**Dictamen NO APTO para depender exclusivamente de la aplicación en competición o autorizar la publicación.** La ruta directa puede rechazar toda la ráfaga de escrituras deportivas cuando coinciden 500 o 1.000 lectores. La pasarela existente permitió aislar lectores en el banco local. El despliegue privado de Render usa el servidor Python directo. La pasarela ensayada es un componente local con un backend de pruebas abierto en loopback. Su lector de caché no implementa por sí solo la invitación privada de Render. Aplicarla al alojamiento exige conservar la barrera de acceso y verificar de nuevo esa configuración y la capacidad del proveedor.

## Resultados

Aplicación activa cotejada en Render. Commit `1542785ee1c5fe2eb6c3594743a86cd8da37176a`, despliegue `dep-dchigcivcj2c73c3mbs0`. Esta versión mantiene intactos el servidor y el motor de competición del despliegue con el que se certificaron las once cuentas. Se repitieron los recorridos de interfaz después de recuperar la rama remota.

La primera regresión de interfaz falló porque la prueba solo reconocía URLs largas de Google Maps. Se adaptó a los enlaces cortos aprobados y la repetición pasó. La prueba de directorios además coteja los seis destinos. No se modificaron los enlaces de la aplicación.


| Prueba | Resultado | Alcance |
|---|---|---|
| Regresiones Node | 106/106 | Núcleo del planificador, acta pendiente, plantillas y validadores |
| Regresiones Python | 33/33 | Competición, códigos, imágenes y plantillas |
| Regresiones de certificación HTTPS | 8/8 | JSON, GPG, identidades y enmascaramiento con datos ficticios |
| Pasarela Go con detector de carreras | 4/4 | Ensayo local compilado con Go 1.24.4. No certifica el estado de seguridad del compilador para el despliegue |
| Simulaciones PostgreSQL | 3/3 | 435 partidos finalizados, 33 clasificaciones contrastadas con un oráculo independiente, tres mejores segundos Sub-11 comprobados con fracciones, 27 cruces condicionales comprobados. Goleadas, penaltis, ascenso de ganadores y perdedores y rectificación antes del cruce frente a bloqueo tras su inicio |
| Ensayos HTTP de operaciones | 2/2 tras recuperación | Copias desechables de 145 partidos. Se abrieron nueve actas, con dos administradores simultáneos. Por ejecución se comprobaron 72 denegaciones de escritura ajena y 72 de lectura, 11 recuperaciones de sesión simulada y reenvíos, un conflicto de revisión, suspensión y reanudación, rechazo de eventos en suspensión y resoluciones de incomparecencia y equipación |
| Migración y recuperación | 2/2 | Migración reversible 140→145 con guardas probadas. Restauración real de un pg_dump con cotejo de 13 tablas, incluyendo actas, roles, resultados, historial y correcciones |
| Chromium | 8 recorridos superados en la ejecución final | Calendario de 145 a 390, 820 y 1440 px. Directorios a 320, 390 y 1440 px. Panel y navegación a 390 px. Importador Excel ficticio con descarga, errores por fila, confirmación y envío al doble de la API |
| HTTPS de cuentas reales | Evidencia previa vigente | 11 sesiones simultáneas autenticadas por código, permisos por campo y rechazo tras el cierre de sesión. Sin cambios en el código de ejecución desde el despliegue certificado |
| Preproducción actual | Solo lectura | 145 partidos, 53 equipos, 12 cuentas y 9 asignaciones. Cero eventos y partidos con actividad. La huella del calendario coincide con la certificada. Sin privilegios directos de lectura o escritura para anon y authenticated en las cinco tablas consultadas |

Las pruebas del cliente de actas cubren pérdida de respuesta y reinicio con el mismo identificador. La pérdida de sesión del ensayo HTTP fue provocada con autenticación local simulada. La prueba HTTPS previa acredita códigos y cierre real de sesión. El informe no acredita una nueva espera hasta la caducidad natural en el inventario actual.

[Registro PostgreSQL y carga](postgresql-y-carga.txt) · [Consulta alojada](preproduccion-solo-lectura.json) · [Once cuentas HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49873781734/job/153690735993)

## Carga local sobre el inventario exacto

Cada nivel inicia una ráfaga de lecturas HTTP en loopback y realiza 11 peticiones deportivas. El primer envío registra goles ficticios. Los siguientes reenvían los mismos identificadores. Se cotejan horarios y campos en todas las respuestas correctas, se recuperan las 11 operaciones al terminar cada ráfaga y se verifica que no se hayan creado duplicados. El p95 se calcula solo con las lecturas correctas.

| Ruta | Lectores | Lecturas correctas | HTTP 503 en lectura | Actas atendidas en la ráfaga | p95 lectura | Máximo actas |
|---|---:|---:|---:|---:|---:|---:|
| Directa | 100 | 100 | 0 | 11/11 | 156 ms | 311 ms |
| Directa | 500 | 413 | 87 | 0/11 | 436 ms | 83 ms, rechazo |
| Directa | 1.000 | 128 | 872 | 0/11 | 270 ms | 35 ms, rechazo |
| Pasarela aislada | 100 | 100 | 0 | 11/11 | 164 ms | 282 ms |
| Pasarela aislada | 500 | 500 | 0 | 11/11 | 464 ms | 186 ms |
| Pasarela aislada | 1.000 | 1.000 | 0 | 11/11 | 808 ms | 139 ms |
| Pasarela aislada | 2.000 | 2.000 | 0 | 11/11 | 1.527 ms | 228 ms |

Cinco niveles aprobaron y dos fallaron. Se omitieron 2.000 en la ruta directa tras el fallo a 1.000. El proceso Python de ensayo registró un máximo aproximado de 142 MiB RSS, incluyendo el cliente de prueba. La cifra excluye PostgreSQL y la pasarela. El ensayo no mide cortes del proveedor, arranque en frío de Render, límites efectivos de Supabase ni carga sostenida HTTPS del despliegue activo.

## Bloqueos y alcance

- Crítico. Aislar lecturas de escrituras en el alojamiento previsto y confirmar que en carga representativa de 500 y pico de 1.000 las operaciones deportivas admitidas finalizan sin pérdida ni duplicación. Preservar el control de acceso privado durante las pruebas. **Sin corrección desplegada**.
- Pendiente. Verificar inicio positivo por superadministración, plantilla Excel y escudos con sesión alojada. En preproducción existen 12 cuentas de tres roles. Los otros tres perfiles funcionales no tienen cuenta alojada y no se crearon nuevas identidades en este ensayo.
- Pendiente. Dispositivos físicos con la versión activa. Safari iPhone con teclado y ambos controles de hora, Android Chrome, Windows y macOS. El ensayo Chromium cubre resoluciones, no esos dispositivos físicos. Tampoco se verificaron en esta campaña red móvil lenta real ni todas las combinaciones de enlaces, escudos, equipaciones y patrocinadores.
- Pendiente. Ensayo físico del procedimiento en papel y conciliación, simulación de caída alojada, comprobación de latencia de arranque y evaluación del aplazamiento o reubicación con retrasos acumulados. El planificador oficial sigue en consulta. Los cambios de horario y decisiones sobre las incidencias deportivas corresponden a Dirección.
- Se corrigió el banco de auditoría para usar el inventario vigente, verificar con un oráculo y medir por separado los HTTP 503 y la recuperación. Se actualizó el generador del material offline para usar la referencia de 145. No hubo escrituras en Supabase alojado, cambios en producción, despliegues ni gastos adicionales.

[Inventario e incidencias deportivas](../calendario-145/README.md) · [Paquete imprimible y Excel](Paquete-emergencia.zip) · [Procedimiento de emergencia](CONTINGENCIA.md)

## Reproducción

`TROFEU_CERT_OPERATIVA=1 TROFEU_CERT_PASARELA=/ruta/a/binario-local bash docs/certificacion/calendario-145/ensayar.sh`. Utiliza exclusivamente PostgreSQL y HTTP en loopback. Omitir la variable de pasarela para medir solo la ruta directa. Las comprobaciones de restauración comparan recuentos y huellas en dos bases desechables distintas.
