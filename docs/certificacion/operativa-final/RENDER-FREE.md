# Capacidad y continuidad en Render Free

El servicio temporal `srv-dchpsjc0916s73e5mus0` se creó en My Workspace, Frankfurt, con plan Free, PostgreSQL efímero, identidades ficticias y resultados de ensayo. Las llamadas deportivas y de espectadores circulan por loopback. La URL exterior solo contesta al control de salud. La aplicación operativa usa su propio servicio y proyecto Supabase. No se conectaron credenciales de este proyecto al ensayo.

| Despliegue de ensayo | Perfil | Observación |
|---|---|---|
| `dep-dchpsu9oc5vc73d6iab0` | Comprobación inicial | La preprueba de 18 solicitudes de autorización simultáneas obtuvo 503 de PostgreSQL. Se separó la preprueba del escenario sometido a carga. |
| `dep-dchpu6ajnfac73bohrrg` | Tandas simultáneas de 500 | 10.432 HTTP 200 y 68 conexiones cortadas. Once escrituras y once reenvíos coincidieron. Máximo 10.894,6 ms en actas. |
| `dep-dchpvsl9fdbs73dingeg` | Tandas simultáneas de 500 con limitador | 1.128 HTTP 200, 12.610 HTTP 429 controlados y 262 cortes de conexión. Once escrituras y once reenvíos coincidieron. Máximo 9.912,2 ms en actas. |
| `dep-dchq1l2jnfac73boqrtg` | Tandas de 500 en un segundo, con limitador | 2.081 HTTP 200, 9.333 HTTP 429 y 86 cortes de conexión. Once escrituras y once reenvíos coincidieron. Máximo 10.598,3 ms en actas. |

El límite observado de CPU fue 0,15 vCPU y el uso alcanzó ese límite durante el estrés. Render indicó 512 MiB de memoria disponible. El contador de transferencia externa no mostró muestras durante las comprobaciones. Se mantuvo la carga en loopback para evitar transferencia pública.

La comprobación independiente de sincronización del despliegue `dep-dchq1l2jnfac73boqrtg` terminó con código 0. Diez resultados ficticios de grupo actualizados, clasificación final verificada, dos semifinales resueltas y rechazo de una revisión obsoleta. Superadministración ficticia pudo descargar y previsualizar la plantilla Excel y actualizar un escudo. Se comprobó el rechazo del operador para esas funciones y HTTP 401 incluso con la copia caliente. El inventario quedó intacto.

[Eventos del servicio de ensayo](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0) · [Punto de restauración de la preproducción privada](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/tree/trofeu-restauracion-antes-limite-espectadores)

## Resultado de certificación

El despliegue `dep-dchq39ou01pc73bufob0` terminó con código 0 en la instancia Free real. Durante 60 segundos se hicieron seis tandas de 500 lectores con llegadas repartidas en diez segundos. De 3.000 consultas, 2.352 recibieron HTTP 200 y 648 recibieron HTTP 429 controlado, sin cortes de transporte. La pasarela tramitó once escrituras simultáneas y once reenvíos durante la carga. El mayor tiempo de acta fue 7.106 ms. Los once reenvíos con sesiones nuevas coincidieron. Se verificaron 72 denegaciones de escritura ajena y 72 de lectura ajena. Quedaron persistidos once goles y nueve tarjetas sin duplicados, con nueve actas cerradas, una revisión concurrente rechazada y trece tablas restauradas y cotejadas. La sincronización volvió a terminar con código 0.

Render midió CPU hasta el límite de 0,15 vCPU y un máximo de 208.916.480 bytes de memoria con un límite de unos 512 MiB. La serie de transferencia externa no tuvo muestras en la ventana revisada. El generador de carga no emitió peticiones por Internet y el servicio temporal quedó suspendido en cuanto se recogieron los resultados. El conector disponible permite suspender el servicio, pero no ofrece eliminación definitiva.

El SHA de aplicación `c9d15a8f87ee34fa1230b0cdee246c7910fbaeab` está activo en preproducción privada mediante el despliegue `dep-dchq4qivcj2c73csvnb0`. La comprobación HTTPS posterior confirmó copia vigente, 145 partidos cotejados, 53 equipos, nueve campos y estado programado, además de HTTP 401 desde fuera de la invitación. [Comprobación posterior](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50014351023/job/154171616055)

**APTO CON RESERVAS para operación privada en el perfil verificado.** Los requisitos de escritura, reenvío, restauración y sincronización se cumplieron bajo carga en la instancia Free, con PostgreSQL en loopback. Las ráfagas extremas conservan el riesgo observado de cortes para espectadores. La prueba de saturación no representa tráfico TLS entrando por Internet ni latencia de Supabase a máxima carga. La aceptación no abre publicación oficial y el procedimiento de contingencia sigue disponible.
