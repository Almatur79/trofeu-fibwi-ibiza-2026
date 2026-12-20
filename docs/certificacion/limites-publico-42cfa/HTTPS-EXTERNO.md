# Rendimiento externo con datos ficticios

Se usaron el servicio gratuito de ensayo y el proyecto Supabase desechable `pewfuuirqfvcxmjezmtr`. La conexión estuvo limitada al entorno de ensayo y el acceso sin invitación devolvió 401. Se comprobó el SHA en el endpoint de salud a través del proxy externo antes de iniciar la carga.

| Tanda | Perfil | Respuestas | Operaciones |
|---|---|---|---|
| Inicial | 3.000 lecturas en 60,02 s | 3.000 HTTP 200 | El cliente de certificación agotó su espera de 18 s. Supabase conservó 11 eventos de 11 autores con 11 identificadores únicos. |
| Certificación | 3.000 lecturas en 60,03 s | 3.000 HTTP 200, cero 429, 5xx o errores de transporte | 11 escrituras, 11 reenvíos con idéntico resultado, 9 actas cerradas. Máximo de confirmación: 15.522,8 ms. |

El perfil equivale a 1.500 espectadores que consultan cada 30 segundos, con llegadas repartidas a 50 por segundo. El generador salió de la instancia de ensayo y utilizó la URL TLS externa. La segunda tanda usó otra selección de partidos ficticios, ajustó el plazo del cliente a los 30 segundos de la webapp y cotejó directamente en Supabase 11 eventos, 11 identificadores, 11 autores y nueve actas cerradas. Las dos tandas contabilizaron en conjunto aproximadamente 51,3 MB, incluida la reserva por respuesta.

[Primer despliegue de ensayo](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/deploys/dep-dcjq4rqvcj2c73eqdvog) · [Segundo despliegue de ensayo](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/deploys/dep-dcjq6jom7kps73b44fl0) · [Comparativa local](rendimiento.jsonl)

Al terminar, se suspendió el servicio de ensayo, se vació su configuración de variables y se solicitó la pausa de Supabase desechable. La base operativa se excluyó de ambas tandas.
