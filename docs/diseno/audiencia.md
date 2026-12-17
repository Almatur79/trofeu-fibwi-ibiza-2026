# Estadísticas de audiencia

En Organización, las cuentas de administración y superadministración pueden abrir «Estadísticas de audiencia». Seleccionar fechas y tráfico y pulsar «Consultar». El CSV usa UTF-8 y separador de punto y coma, y se puede abrir en Excel. El intervalo se expresa en UTC. El CSV incluye los valores agregados, evolución por día y hora, apartados, dispositivos, idiomas, origen del tráfico y pico de cinco minutos. Para una presentación externa, seleccionar «Público», consignar el periodo y describir el alcance de las estimaciones.

La recogida es voluntaria desde Más, con opción de retirar el consentimiento. Se respeta Do Not Track y Global Privacy Control. El identificador se genera en la sesión, se conserva en sessionStorage y solo se guarda su huella. No se almacenan IP, nombres, cuentas, agentes de usuario, URL de procedencia, sitios externos ni coordenadas. Dispositivo significa tamaño de pantalla aproximado. Se separan demostración, preproducción técnica y público. El canal tiene origen en el servidor. No hay público real en la preproducción privada. La demostración solo admite el envío estadístico voluntario y conserva las restricciones de consulta y acceso deportivo.

Una visita es una vista de apartado con consentimiento, deduplicada por sesión, apartado y minuto. Visitantes únicos son sesiones estimadas. Dos pestañas o sesiones pueden corresponder a la misma persona. Activos y pico usan ventanas de cinco minutos. Una señal periódica de presencia actualiza la fila de actividad de la sesión y no suma una vista. Se limita la recogida a un enlace de baja capacidad separado de las actas, con descarte de muestras bajo saturación. El almacenamiento de visitas tiene un tope de 100.000 filas e historial móvil de hasta 30 días. No se efectúa geolocalización, dado que no se ha verificado un origen fiable y autorizado para ese dato.

Render Free usa almacenamiento efímero. Exportar al terminar cada jornada y antes de reinicios o despliegues. Un CSV incluye el intervalo disponible en el momento de la exportación. Si una instancia pierde su historial, se podrán sumar las visitas de intervalos disjuntos, pero los visitantes únicos de varias exportaciones no se pueden deduplicar. Un informe único y resiliente a reinicios necesita almacenamiento persistente autorizado. Las estadísticas siguen siendo opcionales y de alcance parcial. La información de privacidad definitiva corresponde al responsable del tratamiento.

## Pruebas

- Dos pruebas SQLite con datos ficticios para deduplicación, separación de tráfico, picos, caducidad y ausencia de IP.
- API HTTP en contenedor sin red. Administración y superadministración admitidas, cuatro roles denegados, anónimo 401 y exclusión mediante Global Privacy Control.
- Diez pruebas Go con detector de carreras, incluido acceso de escritura estadística voluntario de demostración y denegación del informe.
- Chromium móvil y escritorio con 72 sesiones ficticias, verificación de indicadores y descarga CSV.

[Captura móvil](capturas/audiencia-movil.jpg) · [Captura escritorio](capturas/audiencia-escritorio.jpg)

## Persistencia en preproducción

La instalación actual de Render guarda en Supabase los lotes confirmados. El esquema privado `trofeu_audience` contiene agregados horarios, recuento de picos, huellas de sesión para deduplicación, presencia temporal y recibos de lotes. La aplicación conserva el tráfico consentido y separado por origen. Filtrar «Público» al preparar material para patrocinadores. La advertencia anterior sobre SQLite describe la versión histórica y el entorno de pruebas local.

- El trabajador intenta enviar cada 12 segundos, en un lote de hasta 256 entradas. Un contador horario y el recibo del lote se confirman juntos. Una respuesta perdida se reintenta con el mismo identificador.
- La cola tiene 1.024 entradas. En apagado ordenado se intenta vaciarla. Una caída brusca o una indisponibilidad prolongada puede perder entradas que todavía estaban en memoria. Los agregados ya confirmados sobreviven al reinicio o despliegue. Los datos de la versión efímera anterior no se recuperan automáticamente.
- Las conexiones de audiencia tienen límites propios de espera. Su fallo no impide abrir la aplicación ni registrar un acta. La guarda de tamaño comienza a descartar lotes de audiencia al detectar aproximadamente 24 MiB de tablas estadísticas. La limpieza vence los agregados en 30 días y los recibos de lote en dos días durante la actividad del trabajador.
- Los visitantes únicos estiman sesiones consentidas de navegador por origen. Una persona puede tener varias sesiones. Los activos y los picos se calculan sobre presencia reciente y muestras de lote, y pueden infracontar intervalos cortos. No se almacenan IP ni agentes de usuario.

### Procedencia geográfica

Una opción gratuita sería una base GeoIP Lite consultada localmente, usando en memoria una dirección de cliente entregada por un proxy confiable. No se ha acreditado para esta instalación una cadena de origen que permita hacerlo con fiabilidad y con garantías de tratamiento. La ciudad presenta además errores con redes móviles, VPN y salidas compartidas. Se mantiene la procedencia geográfica desactivada, sin GPS, sin servicios externos y sin almacenamiento de IP.

### Reversión

Volver en Render a `dep-dchvaklg1s2s73d9j4n0` si falla la aplicación. La reversión de código conserva las estadísticas en el esquema separado. Mantener el esquema privado es reversible y evita destruir el histórico. Eliminarlo exigiría preservar previamente sus datos y autorización específica.

### Evidencia del cierre

Despliegue privado `dep-dci007t9fdbs73e488b0`, SHA de aplicación `520119dab728a7e75ddce5c3eeb14eec978f7ce4`. La prueba aislada de PostgreSQL cubrió reapertura desde otro proceso, repetición idempotente y conservación del lote ante fallo temporal de conexión. Tras el despliegue, un único envío HTTPS ficticio quedó confirmado en Supabase como visita técnica, sesión técnica y lote. La demostración siguió operativa, el informe siguió restringido y las huellas de las 145 filas de partidos y las 53 de equipos coincidieron antes y después. [Ejecución HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50089427481/job/154431300840)
