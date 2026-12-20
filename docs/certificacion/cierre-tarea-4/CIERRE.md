# Cierre operativo · tarea #4 · 20 de diciembre de 2026

[Preproducción vigente d7975956](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dck012ugekts739hegj0) · [Reversión 3bd80104](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjs26rtqb8s73f2rjcg). El control de versiones y la reversión no restauran datos. Mantener `TROFEU_PUBLIC_VIEW=off` y `TROFEU_PUBLIC_SQUADS=off` hasta que Dirección autorice destino y ventana. El estado confirmado hoy sigue siendo preproducción privada.

## Presupuesto sin reinicio de cuota

Fuente facturable: capturas del titular del 20 de diciembre recogidas en [la tarea #4](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/issues/4). Render 0,312/5 GB y 26,52/750 h, 19/500 min de compilación. Supabase 0,10/5 GB de transferencia. No se presupone reinicio durante las jornadas. Si el servicio permaneciera despierto 72 horas adicionales y no hubiera otro uso, Render quedaría en 98,52/750 h antes de contabilizar el uso posterior a la captura. La transferencia limita antes que las horas en el modelo.

Se conserva el [modelo anterior](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/trabajo/cierre-cuotas-torneo/docs/certificacion/cierre-cuotas-torneo/CAPACIDAD.md) de 24 horas, mitad a ritmo rápido, 80 % de 304, 1.500 entradas nuevas y 300 aperturas del Quiz. Se añaden tres partidas explícitas:
- **Estáticos y fichas: 0,75 GB** para esas 1.500 entradas, o 500 KB por entrada. El repositorio suma 108.536 B de WebP fuera de la portada y 80.980 B de módulos y hojas de estilos contabilizados sin comprimir. En Supabase se midieron 615.636 B binarios entre 53 escudos y 1.211.855 B de cadenas de equipación, con máximo individual de 34.335 B. El supuesto de navegación es 20 escudos de tamaño medio (232 KB), una equipación de 35 KB, los archivos de interfaz y un margen para cabeceras. Cargar los 53 escudos en cada entrada supera este sobre. El tamaño de la portada y el banco de preguntas ya está en el modelo base.
- **Organización y tráfico residual: 0,20 GB**, reserva operativa, sin tratarla como medición de nueve campos. Contabiliza actas, administración, respuestas de telemetría y solicitudes menores. Recalcular tras la primera jornada.
- **Del corte del panel hasta la apertura: 0,20 GB**, reserva que se sustituye por el consumo real al autorizar. No sumar dos veces el uso ya incluido en una lectura nueva del panel.

| Media simultánea | Base | Total Render desde inicio de mes | Margen de 5 GB |
|---:|---:|---:|---:|
| 150 | 1,43 GB | 2,89 GB | 2,11 GB |
| 350 | 2,34 GB | 3,80 GB | 1,20 GB |
| 500 | 3,01 GB | 4,47 GB | 0,53 GB |
| 750 | 4,14 GB | 5,60 GB | −0,60 GB |

A 500 de media se proyectan 1,32 GB adicionales por jornada (consumo acumulado aproximado 1,83 / 3,15 / 4,47 GB, incluido el punto de partida y la reserva hasta apertura). Un pico adicional de 1.500 espectadores que ya tienen la página, durante diez minutos, cuesta hasta 66 MB en consultas al 80 % de 304. Si además son 1.500 entradas nuevas fuera del modelo, el coste estimado de entrada y archivos es otros 1,51 GB. Esas dos situaciones requieren decisiones distintas.

**Supabase.** La suma de filas serializadas de partidos y equipos fue de 96.002 B. No es el tamaño de red ni incluye todas las consultas. Como sensibilidad, 120 KiB de respuesta de base por renovación × 17.280 renovaciones por 24 h a una cada cinco segundos darían 2,12 GB por caché activa. Dos flujos sostenidos e independientes supondrían 4,25 GB antes de recursos y operaciones privadas. Veinte escudos en Base64 y una equipación por cada una de 1.500 entradas aportarían aproximadamente 0,52 GB antes de cabeceras si cada lectura llega a la base. Añadir 0,10 GB previo y 0,40 GB de reservas operativa y previa da unos 3,14 GB en un escenario de una caché sostenida y 5,27 GB con dos. El modo demostración puede añadir otro flujo. Estos escenarios no sustituyen el contador de Supabase ni garantizan el margen. Consultar el uso real por separado, sin sumar entre proveedores ni atribuir todo el tráfico de Render a Supabase.

**Capacidad acreditada.** El ensayo histórico Render + Supabase aislado atendió 50 consultas/s durante un minuto, con 11 actas y 11 reenvíos sin duplicados. El pico local de 1.500 entradas y la caducidad actual de caché por HTTPS cubren condiciones distintas. Falta capacidad externa acreditada a 60 consultas/s y entrada masiva desde cero. El ensayo aislado de apertura incluyó 429 controlados con posterior recuperación, que no cuentan como 200. No se generó carga intensa contra la preproducción operativa.

## Umbrales y respuesta para ambos proveedores

Dirección designa a la persona de guardia con acceso a los paneles. Su suplente será el segundo administrador, con acceso al panel comprobado antes de la primera jornada. Registrar consumo total de Render y Supabase por separado al abrir y cerrar cada jornada, cada hora durante el juego y tras un pico de entradas o un incidente. A partir de aviso, comprobar cada 30 minutos. Usar paneles y logs existentes, sin añadir sondas de descarga.

- **3,5 GB.** Avisar al suplente y contrastar el crecimiento de la última hora con las horas pendientes. Evitar tráfico de demostración y pausas de diagnóstico no necesarias.
- **4,0 GB.** Dirección decide si reduce o suspende la ventana prevista. Si la proyección consume la reserva operativa, cerrar el acceso público antes de superar el siguiente umbral.
- **4,5 GB.** Cerrar la ventana pública con autorización de Dirección, conservar el acceso privado y pasar al registro manual si quedan actas sin confirmar. Verificar 401 anónimo, acceso privado y reconciliar la cola antes de transcribir. Los umbrales son instrucciones operativas, no cambios de configuración.

## Continuidad, personas y permisos

- El [protocolo de emergencia](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/trabajo/cierre-cuotas-torneo/docs/certificacion/cierre-cuotas-torneo/PROTOCOLO.md) sigue vigente para copia local, registro manual, reenvío idempotente y conciliación. Para esta candidata usa la reversión 3bd80104 indicada arriba.
- El [control de ventana](../operativa-final/CIERRE-APERTURA-SEGURA.md#control-de-dirección) exige origen HTTPS, sesión de Dirección e invitación. El proceso arranca cerrado tras reinicio. Antes de autorizar, Dirección debe confirmar portátil con consola, responsable sustituto y ventana exacta. La validación aislada usa identidades de prueba. La operabilidad desde los dispositivos reales de Dirección no está certificada y no se probó abriendo Render.
- [Once cuentas en candidata](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50649733836) y [recuperación del calendario HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50649733820) se conservan. El [cotejo dirigido de Premios](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50651907685) confirmó aislamiento del operador y denegación anónima, pero no completó la sesión autorizada de Dirección. No hay constancia de superadministración positiva en esta candidata ni permisos del conector para confirmar el borrado de los dos secretos temporales. El titular verifica su retirada en `cuentas-preproduccion` y conserva los demás.
- Pendientes de jugadores o técnicos, según consulta de solo lectura: Sub-9 3, Sub-10 3, Sub-11 9, Sub-12 4, Infantil 6 y Cadete 8. Son 33 equipos. Mantener publicación de plantillas apagada. La recepción y el cotejo de fuentes bloquean la publicación de esas plantillas. La consulta pública del calendario puede autorizarse separadamente.

## Comprobaciones de esta revisión

- 20 de diciembre, 17:45:36 hora de Ibiza. Render confirmó `live` para el commit y despliegue indicados. La búsqueda de 5xx desde las 17:22:30 no encontró entradas en el registro consultado. El paquete de emergencia pasó la comprobación ZIP y las cinco sumas del manifiesto sin acceso a red.
- El binario Go de `d7975956` se ejecutó en un contenedor sin red externa, con PostgreSQL desechable y autenticación sintética. Se comprobaron diez escrituras, dos cruces, rechazo de revisión obsoleta, cierre de acceso con caché caliente y controles de importación y escudos de superadministración. Los tests dirigidos de política de espectadores y reserva operativa también pasaron con detector de carreras. [Resultados aislados](ensayo-aislado.jsonl)
- El ensayo adicional de apertura y reinicio, completado a las 17:48 hora de Ibiza, devolvió **14 HTTP 200 y 58 HTTP 429** con caché fría y recuperó 200. Cerró aun con ETag válido, mantuvo al personal operativo, reabrió con Dirección sintética y volvió a arrancar cerrado. El ensayo no abrió la preproducción ni reemplaza la comprobación en el equipo real de Dirección. [Resultados aislados](ensayo-aislado.jsonl)
