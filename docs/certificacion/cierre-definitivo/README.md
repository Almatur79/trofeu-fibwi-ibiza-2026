# Certificación del 12 de diciembre de 2026

**NO APTO para certificar la operación con el calendario oficial.** Las comprobaciones locales de los módulos ensayados fueron satisfactorias. Falta el HTML definitivo de 140 partidos y la verificación en el entorno HTTPS de pruebas.

| Control | Resultado real | Evidencia |
| --- | --- | --- |
| Reglamento, desempates, Fair Play, límite de goles, penaltis y duración | 12 pruebas deportivas repetidas, con 10.000 comparaciones reproducibles de tablas frente al verificador independiente. Se conserva el contraste reglamentario anterior. | [Ejecución](reglamento.log), [contraste](../2026-12-11-cierre-reglamento/README.md) |
| Procedencia e inventario | El HTML de la rama contiene 146 partidos, 51 equipos y seis categorías. Sub-11 tiene 12 equipos en dos grupos. Se conserva su huella SHA-256. | [Inventario](inventario-html.json) |
| Emparejamientos, horarios, campos, grupos, dependencias, descansos y duplicados definitivos | Pendiente del HTML oficial. | [Inventario localizado](inventario-html.json) |
| Nueve consolaciones Sub-11 en tres escenarios | Pendiente de las referencias de los nueve partidos oficiales. Se conserva la prueba técnica con datos de ensayo para las ramas A/B/C y sorteo. | [Regresión 140 sintética](../2026-12-11-cierre-reglamento/140.log) |
| Simulación íntegra con calendario oficial | Pendiente. Verificar sobre una copia PostgreSQL desechable del inventario recibido. | [Regresión de 143 de ensayo](perfiles.log) |
| Seis roles | Ensayo HTTP y PostgreSQL bajo el rol de base `trofeu_worker`. Se verificaron permisos por campo, acceso y denegación según rol. | [Resultado](perfiles.log) |
| Concurrencia y reenvío | Nueve operadores simultáneos cerraron nueve partidos. Las 18 peticiones de gol y 18 de tarjeta produjeron nueve eventos de cada tipo. Se rechazó el acceso a un campo ajeno. | [Resultado](concurrencia.log) |
| 11 cuentas operativas | Nueve identidades `field_operator` con un único campo cada una y dos identidades `admin` con acceso a los nueve campos. 72 intentos de escritura y 72 lecturas de actas ajenas rechazados. Las 11 enviaron un gol simultáneamente. En la edición concurrente de la misma acta por los dos administradores hubo un éxito y un conflicto de revisión. | [Ensayo HTTP/PostgreSQL](once-cuentas.log) |
| Trazabilidad y recuperación de las 11 cuentas | Se cotejaron autores de eventos y del historial con los UUID de las 11 identidades. El ensayo rechazó los 11 tokens caducados. Tras autenticarse de nuevo, los 11 reenvíos conservaron el evento original y su autor. El proveedor de Auth se simuló en local. | [Ensayo reproducible](../../../tests/nueve_campos.py), [registro](once-cuentas.log) |
| Recuperación y persistencia | Chromium provocó una pérdida de respuesta tras confirmación del servidor, doble pulsación, cierre y reapertura, 401, recarga y reenvío con la misma clave. El gol y el dorsal se conservaron al reiniciar el servidor. | [Móvil](movil.log), [escritorio](escritorio.log) |
| Compilación y OR-Tools | Imagen de Render construida localmente. OR-Tools resolvió un modelo desde esa imagen con la red deshabilitada. | [Compilación](docker.log), [OR-Tools](ortools.log) |
| Reversión SQL | Restauración transaccional de las dos definiciones de RPC modificadas, cotejadas byte a byte con la copia previa. | [Reversión](reversion-sql.log), [comprobación SQL previa](preflight.log) |
| Evidencia gráfica | 18 JPG válidos de Chromium con equipos y jugador ficticios. Vistas de 390 y 412 px en móvil y 1440 px en escritorio. | [Móvil](movil), [escritorio](escritorio), [dimensiones](capturas.log) |
| Hosting real | Pendientes de autorización y ejecución la conexión TLS con Supabase, el acceso HTTPS de Render, los seis perfiles alojados y la dotación de 11 cuentas operativas, los dispositivos físicos y la reversión de Render. | [Integración](INTEGRACION.md) |

Hasta recibir el archivo, se conserva el calendario existente. Una incidencia hallada al contrastar el archivo oficial se elevará a la organización con los identificadores, la regla, la hora local y el campo afectados.

## Estado de congelación

La candidata conserva las evidencias del commit `aba45e3b540731b1331da1f9564b2fb5d2e1d9c3`. La revisión añade un control de dotación de solo lectura, verificado sobre las 11 cuentas del ensayo local con una asignación correcta y otra incorrecta. El HTML oficial sigue pendiente. Los archivos de importación y correspondencia de identificadores, la simulación del inventario real y la autorización del despliegue permanecen bloqueados. [Ejecución del control de dotación](comprobar-cuentas.log)

El HTML oficial se recibió posteriormente en el mensaje y ya se contrastó. Los tres ensayos PostgreSQL de 140 partidos terminaron. La publicación continúa bloqueada por incidencias del horario y correspondencias del catálogo pendientes de confirmar. [Validación oficial y archivos de integración](../calendario-oficial/README.md)
