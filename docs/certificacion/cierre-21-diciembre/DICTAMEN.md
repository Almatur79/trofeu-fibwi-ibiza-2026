# Cierre operativo — actualización 21/12/2026, 08:22 hora Ibiza

## Dictamen provisional

**Candidata aislada con regresión y capacidad local acreditadas; no autorizar todavía apertura pública.** No se modifica la versión operativa, no se activa la analítica, no se aplican migraciones ni se contratan servicios. Las pruebas nuevas de capacidad reproducen los perfiles sobre loopback, no la infraestructura de pago ni la capacidad externa de Render/Supabase. La prueba anterior externa de 50 lecturas/s sigue siendo la referencia de alojamiento.

### Estado real (lectura, sin cambios)

- Render: [d7975956, despliegue live](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dck012ugekts739hegj0); [reversión de código 3bd80104](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjs26rtqb8s73f2rjcg). Consulta de logs 20/12 17:22:30–21/12 08:19:50 (Ibiza) para 500,502,503,504: ningún registro devuelto. No demuestra disponibilidad bajo saturación.
- Supabase preproducción, transacción de solo lectura: 145/145 partidos programados, todos con fecha; 53 equipos, 266 jugadores públicos y 266 operativos (recuentos, no nueva prueba de equivalencia fila por fila), 64 técnicos, 21 equipos con jugadores y técnicos, 32 pendientes; 9 asignaciones, 12 cuentas (9 operador, 2 admin, 1 superadmin); cero marcadores, eventos, votos, premios y marcadores privados. Tamaño BD 18.929.331 bytes. No hay cambios en datos.
- [Regresión integrada 50697598619](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50697598619): cliente, almacenamiento, HTTP/cierre y regresión deportiva privada/pública con analítica apagada, todos success (candidata 465e411f).

### Nuevas pruebas aisladas

[Workflow 50750190123](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50750190123), commit f1a06c38 (misma candidata 465e411f, solo añade el workflow), PostgreSQL desechable y autenticación sintética. Los tres jobs finalizaron success. Los ensayos no usaron red externa durante la ejecución, ni secretos de operadores, ni la base de preproducción. Se inyectaron 7 ms por consulta SQL en los dos perfiles de carga.

| Perfil | Resultado | Actas / reenvíos | Máximo acta |
|---|---|---|---:|
| 60 consultas/s (3 tandas de 1500 en 25 s) | 4500 de 4500 HTTP 200; 0 rechazos/errores | 11/11 | 1575,8 ms |
| 500 entradas nuevas en 10 s | 1356 HTTP 200 + 244 HTTP 304; 0 errores | 11/11 | 1603,7 ms |
| 1000 entradas nuevas en 10 s | 2622 HTTP 200 + 578 HTTP 304; 0 errores | 11/11 | 1624,6 ms |
| 1500 entradas nuevas en 10 s | 3932 HTTP 200 + 868 HTTP 304; 0 errores | 11/11 | 1610,0 ms |
| Cierre con caché fría | 15 HTTP 200, 57 HTTP 429 controlados; recuperó 200 | Dirección y operador de prueba; cierre inmediato; reinicio cerrado | — |

Las tres tandas de espectadores incluyen portada, dos inventarios por visitante y Quiz para uno de cada cinco. Se observaron los once goles y se confirmó atribución de goleador ficticio y reenvío sin duplicado. En 1500 sesiones la primera actualización se vio a 4,221 s desde el comienzo de la tanda; la transferencia de cuerpos fue 1.247.286.428 bytes, *no* transferencia facturada ni estimación completa de activos (faltan recursos de navegación, máscaras de proveedor, etc.). No confundir sesiones durante una ventana de 10 s, peticiones concurrentes y conexiones instantáneas. En ambos perfiles se verificaron 72 denegaciones de escritura ajena y 72 de lectura, reautenticación de 11 cuentas sintéticas, correcciones y 13 tablas restauradas con huellas exactas. No se contabilizan 429 como éxitos.

[Ensayo adicional con analítica activa 50750872065](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50750872065), commit 1159101d44c30b252dbd37c14e078433c640873d: success con 60 lecturas/s (4500/4500 HTTP 200), 20 intentos de visitas/s (1200/1200 HTTP 204), 11 actas y 11 reenvíos idempotentes, máximo 1661,9 ms. 72 denegaciones de escritura ajena y 72 de lectura; 13 tablas restauradas. Las estadísticas confirmaron solamente 731 visitas agregadas de 1200 intentos (60,9%); el HTTP 204 no garantiza contabilización. Totales de hora, día, página y dispositivo coherentes; únicos y geografía nulos; operador rechazado para el informe. **No apto como recuento exhaustivo de audiencia.** La prioridad elegida es no bloquear actas, no forzar reintentos del público. No se ha aislado la causa exacta de todas las omisiones. DDL ejecutado solo sobre PostgreSQL local; interruptor permanece apagado en Render, no se modifica Supabase. Se sigue requiriendo prueba de navegador, revisión de privacidad y aprobación de activación si procede.

### Contingencia

Se recuperó el [ZIP de la candidata activa](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/d7975956d95bf61e1a658edc648be55795d8512a/docs/certificacion/operativa-final/Paquete-emergencia.zip) y se comprobó CRC y las cinco sumas SHA-256 del manifiesto. SHA-256 ZIP: 2ff34319d684e914160cedc68df08751d533d1c90f5ac72ae26b29b23b61a176. En las hojas «Calendario general» y «Por instalación y campo», 145 filas y 145 IDs únicos; cotejo exacto de IDs y hora Ibiza contra el inventario oficial del mismo commit: 145/145 en cada hoja. No se comprobó visualmente la impresión física. Cada campo debe guardar una copia local/impresa y conciliación. Usar reversión **3bd80104** en vez de referencias históricas en el protocolo original; no restaurar BD por una caída de código. Si el marco de premios no permite elegir al rival por plantilla pendiente, conservar voto manual con nombre y dorsal real, conciliar posteriormente sin duplicar, antes de confirmar trofeos.

### Presupuesto actualizado (no es contador facturable)

Las series Render desde 1/12 suman 270,44 MB operativos y 56,56 MB de ensayo = **327,00 MB** (telemetría de dos servicios, no saldo contable). La captura del titular del 20/12 marcaba 312 MB/5 GB y 26,52/750 h, sin tarjeta. Supabase: 0,10/5 GB egress en la captura anterior; el tamaño BD de hoy no permite actualizar ese saldo. Conservar reservas del [informe 20/12](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/e104b8764d3c600ab903e361f97ebb6944da0e90/docs/certificacion/cierre-tarea-4/CIERRE.md) (0,75 GB estáticos/fichas + 0,20 GB operaciones + 0,20 GB pretorneo; no sumar consumo ya contabilizado). Como sensibilidad, sustituyendo el punto de partida por 0,327 GB, sin asumir reinicio:

| Media simultánea | Base estimada | Total Render desde inicio de mes | Margen 5 GB |
|---:|---:|---:|---:|
| 150 | 1,43 GB | 2,907 GB | 2,093 GB |
| 350 | 2,34 GB | 3,817 GB | 1,183 GB |
| 500 | 3,01 GB | 4,487 GB | 0,513 GB |
| 750 | 4,14 GB | 5,617 GB | −0,617 GB |

A 500 medios se proyectan ~1,32 GB adicionales por jornada (consumo acumulado ~1,85 / 3,17 / 4,49 GB, con reservas configuradas). 1500 entradas nuevas adicionales ≈1,51 GB en modelo conservador previo, no incluidas en estas cifras. A 1500 espectadores ya conectados durante diez minutos, ~36.000 consultas y hasta 66 MB al 80% de 304. Con saldo de 5 GB no acreditar escenario alto e ilimitado. Para Supabase, el escenario de dos flujos de caché sostenidos previo continúa ~5,27 GB frente a límite 5 GB; no confundir con el tamaño de BD. Quedan por confirmar los contadores facturables y una decisión de capacidad si el perfil supera el margen. Sin modificar planes ni tarjeta. Umbrales de aviso 3,5/4,0/4,5 GB por proveedor según protocolo anterior.

### Acciones manuales imprescindibles, agrupadas

1. Dirección: entrar en sesión privada con su cuenta y superadministración real (no compartir códigos en chat), comprobar sección Premios y controles administrativos de lectura sin registrar votos, enviar confirmación sin claves. Mantener protegido el control de ventana. Verificar retirada de los dos secretos de ensayo temporales ya utilizados en el entorno protegido de GitHub.
2. Actualizar los paneles de uso de Render y Supabase antes de apertura. Aprobar perfil o alternativa de capacidad dentro del límite total indicado por Dirección; no asumir que el precio nominal o el límite de uso son un tope de tarjeta.
3. Confirmar destino, horario y responsable de guardia/suplente con acceso a dispositivo y protocolo, autorización expresa de apertura sólo cuando corresponda. Si no se acredita la capacidad pública, mantener servicio privado y circuito de actas. No activar plantillas públicas sin autorización específica.

**Pendientes de hoy:** capacidad HTTPS real de 60/s y 1500 entradas no queda acreditada por estos ensayos, saldos facturables, acceso positivo de Dirección/superadministración real, privacidad, prueba de navegador y decisión sobre cobertura incompleta de analítica activa, autorización de cambios/deploy/apertura. El resto de plantillas sigue pendiente de recepción; no rellenar datos no confirmados.
