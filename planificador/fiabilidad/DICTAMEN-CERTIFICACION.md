# Certificación interna · Trofeu fibwi Ibiza 2026

**Dictamen del 3 de diciembre de 2026 · NO APTO para avanzar a producción.**

La rama parte de la integración 56a2a9d e incorpora el trabajo previo de fiabilidad de cb402dc. Esta fase se limitó a correcciones, pruebas, evidencias y documentación. Las escrituras se realizaron en copias desechables locales. No se modificaron main, el proyecto Supabase de producción ni la aplicación pública. No se contrató ningún servicio.

## Evidencia por requisito

| Área | Resultado y alcance |
| --- | --- |
| A · Reglamento y calendario | El oráculo independiente verificó 146 partidos, 51 equipos, seis categorías, seis instalaciones y 373 recorridos. Comprobó descanso, cinco minutos de calentamiento, aforo deportivo, horarios, terreno, CD Génova y CE Cide. Las pruebas alteran partidas de ejemplo para detectar infracciones. El texto oficial contempla siete categorías. La aplicación conserva el inventario operativo de seis. |
| B · Simulación matemática | Ejecución conservada de **10.000 torneos completos**, 1.460.000 partidos y 320.000 cruces comparados. Semilla 2026122902. Cero discrepancias entre motores. Incluyó 39.330 goleadas, 3.557 bloques de empates múltiples, 159.629 tandas y 10.000 actas generadas con expulsión y anulación. Cada torneo reabrió y contrastó un resultado antes de liberar cruces dependientes. Hubo 200.000 comparaciones de tablas. |
| B · Simulación HTTP | **100 torneos completos** con el manejador HTTP real y una base SQLite temporal distinta por torneo. Semilla 2026120301. 14.600 partidos, 3.200 cruces y cero discrepancias. La evidencia anterior de dos torneos sobre PostgreSQL y GoTrue se conserva por separado. Esta ejecución no equivale a cien torneos sobre PostgreSQL. |
| C · Seguridad y menores | Inventario de tablas, RLS, políticas y funciones de la copia PostgreSQL. Seis roles con GoTrue y comprobaciones positivas y negativas. La lectura de un acta de otro terreno y el inicio de ese partido se rechazaron. Un nombre sintético privado fue visible a administración y quedó fuera de respuestas públicas y de la consulta de un responsable de un terreno ajeno. Las pruebas no usaron datos reales de menores. |
| C · Dependencias y credenciales | PyPI no comunicó vulnerabilidades conocidas para las 13 dependencias directas y transitivas del entorno Python auditado. La pauta de credenciales revisada encontró un ejemplo documental con variable de entorno, no una contraseña incrustada. La consulta de Go falló por acceso denegado a su base de avisos. Falta completar la revisión de la imagen, biblioteca estándar Go y dependencias de la infraestructura definitiva. |
| D · Integridad | Se repitieron los dos fallos críticos anteriores. Un sorteo múltiple exige su referencia y la proyección pública omite esa evidencia privada. Un gol cuya respuesta se perdió pudo reenviarse tras recargar, con un solo evento confirmado. Con cruce asignado, una reapertura retiró la plaza y el nuevo cierre la restauró. Con cruce iniciado se bloqueó. El bloqueo con cruce finalizado, las carreras de revisión y el fallo intermedio de publicación constan en la evidencia integrada previa. Nueve escenarios adicionales de resolución del Comité probaron causas, revisiones y funciones autorizadas. |
| E · Rendimiento | Ráfagas de 100, 500, 1.000, 2.500 y 5.000 lecturas sin errores en loopback. En cada nivel se introdujo un gol y se repitió la misma petición. El acta terminó con cinco goles y cinco eventos. A 5.000, p95 de lectura de 1.309,6 ms y confirmación de gol de 308,3 ms con solicitudes aún en curso. Se registraron CPU y RSS de la aplicación y la pasarela. |
| E · Entrada pública saturada | Se detectó que las páginas y los recursos anónimos compartían el cupo de las actas. Se separaron cupos de navegación anónima, inicio de sesión y API autenticada. Una prueba Go con la cola pública ocupada siguió admitiendo inicio de sesión y escritura autenticada. La ráfaga anterior y la campaña prolongada se iniciaron antes de este cambio de pasarela y no certifican el comportamiento exacto de su binario definitivo bajo carga sostenida. |
| F · Recuperación | Con GoTrue real de TTL breve, un token funcionó antes de caducar y recibió HTTP 401 en lectura y publicación tras caducar. Un nuevo acceso recuperó la misma revisión. Se mantuvo una desconexión de PostgreSQL de 120 segundos en ensayo aislado y la recuperación conservó la revisión. El reinicio recuperó el acta de cinco goles. Se restauró un volcado y cotejaron 13 tablas por número de filas y huella SHA-256, incluyendo calendario, resultados, actas, clasificaciones, historial y auditoría. El Auth reconstruido no equivale a una restauración de cuentas reales. |
| G · Planificador | Ensayados 15, 30, 60, 90 y 120 minutos de retraso con bloqueos e historial. OR-Tools resolvió un cierre parcial moviendo un partido. El oráculo comprobó los 146 horarios propuestos. En un cierre de jornada completa no se encontró propuesta verificable dentro del tiempo de búsqueda. El borrador se conservó. Un partido bloqueado impidió el ajuste. Los partidos iniciados están protegidos por las pruebas de edición y rectificación. |
| H · Interfaz | Los seis paneles se recorrieron con Chromium a 390 y 1280 píxeles. La primera pasada detectó selectores sin nombre accesible. Se añadieron y Axe devolvió cero incidencias en las seis vistas examinadas. Se conserva la prueba previa de los cinco idiomas, logotipos y navegación por teclado. Falta una comprobación completa de estados, lectores de pantalla y dispositivos físicos. |
| I · Paquete manual | ZIP autónomo con calendario PDF y Excel, acta imprimible, conciliación, plantillas de clasificación, cuadro, manual impreso y manifiesto SHA-256. Se extrajeron y comprobaron los 146 identificadores del PDF y XLSX, los 32 identificadores del cuadro, 51 equipos y la integridad del ZIP. |
| J · Cobertura | 81,30% combinado de sentencias y ramas. Cobertura de ramas agregada 505/684 (73,83%). Cálculo de clasificación 12/12, resolución de cruces 8/8 y validación de marcador 22/22. Acta 17/18, resolución del Comité 15/16, corrección 8/12, clasificación autorizada 16/20, autenticación 10/14 y cambio/publicación 28/44. El 95% todavía no se alcanza en varios flujos críticos. |

## Criterios de liberación y bloqueos

| Criterio | Estado |
| --- | --- |
| Cero discrepancias entre motores | Verificado para las simulaciones ejecutadas. |
| Cero accesos no autorizados | Verificado en la matriz y las peticiones de ensayo. No certifica ausencia universal de vulnerabilidades. |
| Cero pérdidas o duplicaciones | Verificado en las carreras, el reenvío, las ráfagas con acta, la avería inyectada y las restauraciones probadas. |
| Copia de seguridad restaurada | Verificado por huellas en otra base local. |
| Cero defectos críticos o graves abiertos en el despliegue definitivo | Bloqueado. Falta comprobar la infraestructura final y cerrar la revisión de dependencias y reglas operativas de la edición. |
| Cobertura de al menos 95% en ramas críticas y pruebas obligatorias completas | Bloqueado. Persiste cobertura inferior al objetivo en autenticación, escritura/publicación, actas y rectificaciones. |
| Perfil sostenido de 30 y 60 minutos | Pendiente al cierre de esta revisión. La campaña se lanzó con 500 lectores por oleada regular y 5.000 por pico, con acontecimientos registrados desde campo. El registro archivado es parcial. No se declaran superados esos intervalos. |
| Despliegue definitivo con TLS y dispositivos reales | Bloqueado. Falta la prueba sostenida sobre la configuración candidata, comprobación física y simulacro del Comité. |

[Revisión de operaciones sobre clasificaciones y eliminatorias](OPERACIONES-DEPORTIVAS.md)

Los riesgos residuales incluyen bloqueo de Auth/SQL, conexión WAN, saturación del proxy o de recursos compartidos, cambios de resultados con una decisión pendiente del Comité y dependencia del procedimiento manual ante un corte total. La cobertura de código es un indicador complementario. La fiabilidad se juzga con las invariantes deportivas, las pruebas de fallo y la recuperación efectiva.

[Paquete de emergencia](emergencia/Paquete-emergencia.zip) · [Alcance del reglamento](REGLAMENTO-ALCANCE.md) · [Supervisión](SUPERVISION.md) · [Evidencias](evidencia-certificacion)
