# Supervisión durante el torneo

Dirección autoriza publicaciones, activa el modo manual y decide el regreso al modo digital. Competición comprueba actas, resultados, clasificaciones y cuadros. Soporte técnico observa pasarela, servidor deportivo, Auth y PostgreSQL. Cada rol necesita un sustituto y un canal interno operativo. Usa la copia de emergencia de la última publicación y marca su revisión en papel.

Antes del primer partido, coteja el inventario público con la revisión de dirección. Comprueba lectura pública, sesión de campo, reloj en Europe/Madrid, permisos, respaldo y acceso a los registros. Ensaya la restauración en una base separada. Mantén credenciales y actas privadas fuera de los registros de diagnóstico.

| Señal | Detección | Acción |
| --- | --- | --- |
| Desfase de calendario, marcador o cuadro | Inventario esperado, comparación de revisión e integridad periódica | Congelar publicaciones. Registrar partido y revisión. Competición coteja con el acta. |
| Fallo público | Medir HTTP 503, tiempos y tamaño válido de la instantánea cada 30 segundos | Mantener separada la cola de actas. Avisar a comunicación y conservar el último calendario firmado por el cauce manual. |
| Fallo de actas | Lectura autenticada desde el entorno de control. Distinguir 409, 422 y 503 | Recargar ante 409. Cotejar las reglas ante 422. Conciliar antes de repetir una escritura tras un error de red. Activar actas manuales si persiste. |
| Degradación de capacidad | Éxitos por ruta, duración p95, CPU, RSS, conexiones SQL, esperas, espacio y edad de copia | Alertar al superar 2 s p95 en lectura o bajar del 99,9% correcto durante el perfil previsto. Si una escritura no se confirma, dar prioridad a las actas y congelar cambios de agenda. |
| Corte de Auth o PostgreSQL | Comprobar ambos por separado y verificar su recuperación con una lectura completa | Usar acta manual hasta recuperar verificación. Revisar cambios pendientes antes de reabrir escrituras. |
| Rectificación tras un cruce activo | Comparar acta firmada y dependencias del cuadro | Elevar al Comité. Registrar el motivo y conservar resultados. Mantener congelada la actualización automática del cuadro afectado. |

Las sondas automáticas del torneo son de lectura. Usa métricas agregadas y un registro de incidencia con hora, revisión y acciones. Conserva folios, decisiones y huellas con acceso limitado. [Contingencia manual](CONTINGENCIA.md)

## Infraestructura sin contratación

El entorno de prueba tenía una cuota de 2 CPU y un límite de 8 GiB. Las dos ráfagas HTTPS archivadas atendieron 500 y 1.000 conexiones simultáneas sin errores. En el ensayo más reciente, Python alcanzó 113 MiB de RSS aproximadamente y la pasarela pública 41 MiB a 500 y 60 MiB a 1.000. Son máximos de esos procesos durante las ráfagas. El dimensionamiento definitivo incluye la pasarela privada, conexiones, disco, copias, conexión WAN, Auth y PostgreSQL. [Perfil vigente](CAPACIDAD-OPERATIVA.md)

La instalación definitiva necesita un equipo existente con operación continua durante las jornadas, HTTPS válido, conexiones autorizadas a Supabase, supervisión de procesos, colas separadas, respaldo en un destino separado y una ruta de acceso interna para actas. La pasarela reserva cupos distintos para navegación anónima, inicio de sesión y API autenticada. El servidor deportivo verifica la autenticación y los permisos. Los cupos no garantizan disponibilidad frente a saturación de red, sistema operativo o intentos con cabeceras Bearer arbitrarias.

No hace falta contratar otro servicio para repetir el ensayo local. Falta confirmar que una infraestructura existente de la organización pueda ofrecer operación continua, TLS y el perfil sostenido con esa configuración. El entorno de ensayo no acredita esa capacidad.
