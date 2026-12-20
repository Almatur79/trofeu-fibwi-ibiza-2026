# Capacidad y cierre técnico

## Cambio certificado en la rama de trabajo

La lectura automática conserva el intervalo aleatorio de 20–30 segundos mientras haya un partido en juego, en descanso, próximo a empezar en cinco minutos o programado dentro de los últimos quince minutos. Fuera de esas ventanas pasa a 50–70 segundos. El temporizador no envía peticiones en segundo plano, sin conexión ni desde una sesión de organización. Al volver con una copia antigua, el navegador reparte las solicitudes en 1–5 segundos y conserva el ETag. Después de un fallo sigue vigente el intervalo de reintento, incluido `Retry-After`. El cliente de actas, los límites del servidor y el acceso a PostgreSQL conservan el código certificado anterior.

## Escenarios de transferencia

Supuestos. Tres jornadas de ocho horas, la mitad en directo o en ventana rápida, audiencia media constante durante las horas activas, 1.500 entradas nuevas durante las tres jornadas y 300 aperturas del Quiz. Las entradas suman 0,76 GB. Cada respuesta incluye un margen de 600 bytes. Los cuerpos comprimidos medidos previamente por HTTPS privado fueron 493.447 B de portada, 6.218 B de inventario y 18.075 B de Quiz. Se excluyen otros recursos, tráfico privado y consumo anterior. Un 304 transmite cabeceras y cero bytes de cuerpo.

| Audiencia media | Consultas periódicas | 95 % de 304 | 80 % de 304 | Si todas las horas son rápidas, 95 % de 304 |
|---:|---:|---:|---:|---:|
| 150 | 367.200 | 1,09 GB | 1,43 GB | 1,23 GB |
| 350 | 856.800 | 1,54 GB | 2,34 GB | 1,86 GB |
| 500 | 1.224.000 | 1,87 GB | 3,01 GB | 2,33 GB |
| 750 | 1.836.000 | 2,43 GB | 4,14 GB | 3,12 GB |

Operaciones por espectador en 24 h. `43200/25 + 43200/60 = 2448`. La cadencia uniforme anterior suponía `86400/25 = 3456`. La reducción en el modelo es del 29,2 % sobre el número de consultas. La reducción de CPU facturada depende del perfil real y no se extrapola de ese porcentaje.

Diez minutos con 1.500 espectadores y partidos activos implican aproximadamente 36.000 consultas, 60/s y 33–66 MB si el porcentaje de 304 está entre el 95 % y el 80 %, sin contar entradas. Si además entran desde cero 1.500 visitantes, añadir aproximadamente 0,76 GB antes de imágenes y otros recursos. El ensayo HTTPS aislado con Supabase gestionado acredita 50 lecturas/s durante un minuto, 11 escrituras y 11 reenvíos, sin errores 5xx o 429. Medición histórica de la infraestructura del ensayo, no una curva extrapolada de CPU ni certificación de un pico de nuevas entradas a 60/s. [Datos de referencia](../final-14a/RESULTADOS.md)

## Lecturas autorizadas de capacidad

- Render mantiene el servicio privado en el plan gratuito. Las series horarias `bandwidth_usage` desde el 1 de diciembre sumaron 247,5 MB para preproducción y 56,6 MB para ensayo. La suma de 304,1 MB es telemetría de los servicios visibles. El conector no expone el contador agregado de facturación, las horas gratuitas restantes ni el saldo exacto imputable a la referencia de 5 GB.
- Supabase confirmó la organización de plan Free, la preproducción activa y una base de 18.921.139 bytes. La consulta de inventario devolvió 145 partidos, 53 equipos, 251 jugadores y 61 técnicos. El conector no ofrece el contador agregado mensual de transferencia.
- El laboratorio externo está suspendido en Render y la base de ensayo está inactiva en Supabase. Se ha conservado ese estado mientras no haya un saldo verificado y una conexión de ensayo aprovisionada. Los ensayos de navegador usan exclusivamente datos aislados. [Protocolo de emergencia](PROTOCOLO.md)

## Regresión y reversión

- Pasaron 143 pruebas JavaScript, 8 del formato de cuentas, los recorridos Chromium y WebKit y las pruebas de continuidad del acta y de reanudación del sondeo. Se reprodujo una espera de escritura de 16 segundos y el reenvío del mismo identificador después de un 503 simulado. [Ejecución WebKit](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50621246149)
- Render activó `3bd8010` en `dep-dcjs26rtqb8s73f2rjcg`. El punto de reversión `8feca2b` tiene etiqueta remota `trofeu-restauracion-8feca2b` y despliegue `dep-dcjrrrs0916s73bs1rig`. No hubo cambios de variables de apertura. [Render privado](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjs26rtqb8s73f2rjcg)
- Tras el despliegue, la comprobación de solo lectura devolvió 145 partidos programados, huella `1e6ab86642500a3d7508788b5862963d`, 53 equipos, 9 asignaciones, 12 cuentas, 251 jugadores, 61 técnicos y cero eventos o votos. Los cinco documentos del manifiesto del paquete de emergencia coinciden con sus sumas SHA-256 sin acceder a Internet.
- El cotejo HTTPS posterior al despliegue pasó para la candidata exacta y el cierre anónimo. El ensayo autenticado pudo verificar al operador y la denegación de Premios en demostración. Faltó un código utilizable de Dirección y la validación del paquete de las once cuentas se detuvo por el formato de la entrada. El entorno protegido sigue limitado a `trabajo/certificacion-interna`. [Certificación HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50621355141)
