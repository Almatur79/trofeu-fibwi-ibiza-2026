# Estadísticas de audiencia

En Organización, las cuentas de administración y superadministración pueden abrir «Estadísticas de audiencia». Seleccionar fechas y tráfico y pulsar «Consultar». El CSV usa UTF-8 y separador de punto y coma, y se puede abrir en Excel. El intervalo se expresa en UTC. El CSV incluye los valores agregados, evolución por día y hora, apartados, dispositivos, idiomas, origen del tráfico y pico de cinco minutos. Para una presentación externa, seleccionar «Público», consignar el periodo y describir el alcance de las estimaciones.

La recogida es voluntaria desde Más, con opción de retirar el consentimiento. Se respeta Do Not Track y Global Privacy Control. El identificador se genera en la sesión, se conserva en sessionStorage y solo se guarda su huella. No se almacenan IP, nombres, cuentas, agentes de usuario, URL de procedencia, sitios externos ni coordenadas. Dispositivo significa tamaño de pantalla aproximado. Se separan demostración, preproducción técnica y público. El canal tiene origen en el servidor. No hay público real en la preproducción privada. La demostración solo admite el envío estadístico voluntario y conserva las restricciones de consulta y acceso deportivo.

Una visita es una vista de apartado con consentimiento, deduplicada por sesión, apartado y minuto. Visitantes únicos son sesiones estimadas. Dos pestañas o sesiones pueden corresponder a la misma persona. Activos y pico usan ventanas de cinco minutos. Una señal periódica de presencia actualiza la fila de actividad de la sesión y no suma una vista. Se limita la recogida a un enlace de baja capacidad separado de las actas, con descarte de muestras bajo saturación. El almacenamiento de visitas tiene un tope de 100.000 filas e historial móvil de hasta 30 días. No se efectúa geolocalización, dado que no se ha verificado un origen fiable y autorizado para ese dato.

Render Free usa almacenamiento efímero. Exportar al terminar cada jornada y antes de reinicios o despliegues. Un CSV incluye el intervalo disponible en el momento de la exportación. Si una instancia pierde su historial, se podrán sumar las visitas de intervalos disjuntos, pero los visitantes únicos de varias exportaciones no se pueden deduplicar. Un informe único y resiliente a reinicios necesita almacenamiento persistente autorizado. Las estadísticas siguen siendo opcionales y de alcance parcial. La información de privacidad definitiva corresponde al responsable del tratamiento.

## Pruebas

- Dos pruebas SQLite con datos ficticios para deduplicación, separación de tráfico, picos, caducidad y ausencia de IP.
- API HTTP en contenedor sin red. Administración y superadministración admitidas, cuatro roles denegados, anónimo 401 y exclusión mediante Global Privacy Control.
- Nueve pruebas Go con detector de carreras, incluido acceso de escritura estadística voluntario de demostración y denegación del informe.
- Chromium móvil y escritorio con 72 sesiones ficticias, verificación de indicadores y descarga CSV.

[Captura móvil](capturas/audiencia-movil.jpg) · [Captura escritorio](capturas/audiencia-escritorio.jpg)
