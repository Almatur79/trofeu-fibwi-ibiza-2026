# Cierre operativo del Trofeu fibwi Ibiza 2026

Candidata privada `8feca2ba5abdcc3af10e8de17d0b1218aaadb82e` en Render. Para revertir, seleccionar el despliegue `dep-dcjqudafngtc73eps1k0` de `53433c6` o redesplegar la etiqueta `trofeu-restauracion-53433c6`. La corrección no requiere revertir una migración ni restaurar datos. Mantener cerradas las opciones de apertura pública y plantillas.

[Despliegue actual](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjrrrs0916s73bs1rig) · [Punto de restauración](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjqudafngtc73eps1k0)

## Regresiones e integridad

- Chromium y WebKit observaron «Guardando el acta…» durante 16 segundos de espera simulada. Los controles de envío y reintento quedaron bloqueados. Dos pulsaciones produjeron una sola petición inicial. Un 503 inyectado activó la recuperación con el mismo identificador y un solo acontecimiento lógico. El guardado quedó confirmado tras la respuesta y el calendario conservó su copia durante el fallo y se recuperó con HTTP 304. [WebKit](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50620035039)
- Los recorridos automatizados públicos pasaron en Chromium y WebKit. En Chromium se inyectó un nuevo resultado aislado y se comprobaron tanteo en Favoritos, puntos en Clasificación y ficha de equipo, y goles a favor y en contra en los detalles estadísticos. Pasaron 141 pruebas JavaScript. [Pruebas reproducibles](../../../tests/)
- El servidor, las consultas y el motor de competición conservan el código del ensayo anterior. Se reutilizan 1.000 simulaciones, 145.000 partidos y 11.000 clasificaciones, con las tres ramas de Sub-11, premios y generación de cruces. También se conserva la comprobación física de impresión de Premios documentada por Dirección. [Regresión alojada y deportiva](../final-14a/RESULTADOS.md)
- Supabase, solo lectura. 145 partidos programados, huella `1e6ab86642500a3d7508788b5862963d`, 53 equipos, 9 campos con asignación, 12 cuentas, 251 jugadores, 61 técnicos y cero eventos o votos. Hay 33 equipos sin jugadores ni técnicos incorporados. El recuento no certifica que las otras plantillas estén completas.
- RLS activo en jugadores, técnicos, asignaciones, eventos, roles y premios. Los permisos efectivos impiden la lectura directa de las tablas revisadas a `anon` y `authenticated`. El almacenamiento no tiene contenedores públicos. Las 209 fichas de jugadores y 48 de técnicos etiquetadas para publicación están sujetas al cierre general de plantillas. La revisión técnica verifica el filtro y la exposición, no las autorizaciones individuales de publicación.

## Alojamiento y capacidad

El ensayo externo con Render y Supabase gestionado aislado atendió 3.000 consultas en 60 segundos, con 11 escrituras y 11 reenvíos confirmados, 9 actas cerradas y cero errores 429, 5xx o de transporte. La escritura más lenta tardó 14,21 segundos. Un pico local de 1.500 sesiones entrando desde cero también confirmó las actas, pero no mide la capacidad de Render para esa pauta de llegadas. [Evidencia comparativa](../final-14a/RESULTADOS.md)

Render informó un máximo muestreado de 171 MiB de memoria sobre 512 MiB y 0,168 vCPU sobre el límite nominal de 0,15 vCPU, un pico de CPU durante el ensayo. La base de preproducción ocupa aproximadamente 18,9 MB. El límite de 60 conexiones configurado en PostgreSQL no equivale a capacidad sostenida del agrupador. El proceso de lectura de la copia pública comparte resultados y consulta la base como máximo una vez cada 5 segundos por instancia y canal durante tráfico sostenido. Las operaciones privadas aportan su propio consumo. Tres jornadas de ocho horas requieren 24 horas activas de referencia, o 72 si la instancia permanece despierta durante tres días completos. El saldo mensual del workspace no se pudo verificar.

### Transferencia durante las tres jornadas

El HTTPS privado devolvió 493.447 B de portada, 6.218 B de inventario y 18.075 B de Quiz comprimidos. El 304 condicional tuvo cero bytes de cuerpo. El modelo añade una reserva de 600 B por respuesta para cabeceras y transporte, supone una consulta cada 25 segundos durante 24 horas, 1.500 entradas nuevas en total y 300 aperturas del Quiz. Las entradas suman 0,76 GB. Las cifras excluyen imágenes, otros recursos, tráfico privado y el consumo previo del workspace. No equivalen a la facturación de Render.

| Audiencia media en 24 h | Inventarios que responden 304 | Consultas periódicas | Transferencia estimada |
|---:|---:|---:|---:|
| 350 | 95 % | 1.209.600 | 1,86 GB |
| 350 | 80 % | 1.209.600 | 2,99 GB |
| 1.500 | 98 % | 5.184.000 | 4,51 GB |
| 1.500 | 95 % | 5.184.000 | 5,48 GB |
| 1.500 | 80 % | 5.184.000 | 10,31 GB |

La tasa de respuestas 304 depende de cuántas actualizaciones haya en competición y no es una tasa garantizada. Una hora a 1.500 espectadores implica 216.000 consultas y 60 por segundo en promedio. El ensayo externo acreditó 50 por segundo durante un minuto, con actas concurrentes. La referencia de 5 GB mensuales no permite dar por cubierta una audiencia de 1.500 espectadores sostenida. Diez minutos al mismo promedio suponen 36.000 consultas, unos 33 MB de actualización periódica si el 95 % responde 304, más las entradas y recursos.

## HTTPS y dictamen

El cotejo HTTPS de la candidata exacta pasó, con huella normalizada `c40603791c77e34d7a0b9495d1e831116aadaa933bae481ed610a2cbbc3d5593`. El Quiz pasó en los cinco idiomas y cinco tamaños. Nueve rutas anónimas devolvieron 401, incluidas rutas de plantillas. El operador autenticado pudo consultar su acta y tuvo denegada el acta ajena. La demostración no tuvo acceso a Premios. La comprobación de administrador quedó sin cobertura porque el entorno protegido no proporcionó un código de Dirección utilizable. La comprobación de los once códigos tampoco pudo iniciarse porque el material configurado no contiene el formato exigido. [Resultados y mediciones HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50620056704/job/156195424407)

**APTO CON CONDICIONES.** Queda verificar HTTPS con una credencial autorizada de Dirección, cerrar la certificación de las once identidades si sigue siendo requisito y confirmar margen real de transferencia y capacidad para la previsión de asistencia. Si la previsión requiere sostener 1.500 espectadores, el límite de referencia de 5 GB no queda cubierto. Quedan también las plantillas pendientes y la autorización expresa de apertura. No hubo escrituras de ensayo en la base oficial, cambios en producción, contratación ni apertura pública.
