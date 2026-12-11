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
| Recuperación y persistencia | Chromium provocó una pérdida de respuesta tras confirmación del servidor, doble pulsación, cierre y reapertura, 401, recarga y reenvío con la misma clave. El gol y el dorsal se conservaron al reiniciar el servidor. | [Móvil](movil.log), [escritorio](escritorio.log) |
| Compilación y OR-Tools | Imagen de Render construida localmente. OR-Tools resolvió un modelo desde esa imagen con la red deshabilitada. | [Compilación](docker.log), [OR-Tools](ortools.log) |
| Reversión SQL | Restauración transaccional de las dos definiciones de RPC modificadas, cotejadas byte a byte con la copia previa. | [Reversión](reversion-sql.log), [comprobación SQL previa](preflight.log) |
| Evidencia gráfica | 18 JPG válidos de Chromium con equipos y jugador ficticios. Vistas de 390 y 412 px en móvil y 1440 px en escritorio. | [Móvil](movil), [escritorio](escritorio), [dimensiones](capturas.log) |
| Hosting real | Pendientes de autorización y ejecución la conexión TLS con Supabase, el acceso HTTPS de Render, las seis cuentas alojadas, los dispositivos físicos y la reversión de Render. | [Integración](INTEGRACION.md) |

Hasta recibir el archivo, se conserva el calendario existente. Una incidencia hallada al contrastar el archivo oficial se elevará a la organización con los identificadores, la regla, la hora local y el campo afectados.
