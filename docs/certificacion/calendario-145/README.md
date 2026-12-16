# Cambio de calendario a 145 partidos

Estado **en revisión**. La rama contiene la preparación local. El calendario alojado sigue en 140 partidos y 51 equipos. El Excel suministrado es la fuente de las 145 filas y no se ha corregido ningún horario ni cruce.

## Inventario y diferencias

- Altas de equipo. `u11-penya-independent`, Alevín Sub-11 Grupo B, y `u12-penya-independent`, Alevín Sub-12 Grupo A. No se encontró un escudo disponible en el equipo existente del mismo club en preproducción. Se utilizan las iniciales.
- Ocho partidos de grupo nuevos, cuatro por equipo. Se conservan los IDs de los 137 partidos mantenidos, incluidos los trece modificados. Los ocho nuevos identificadores derivan de la categoría, el grupo y los equipos.
- Trece modificaciones. Dos partidos de grupo Sub-11 cambian de hora y de pista. Siete consolaciones Sub-11 cambian sus orígenes condicionales. Sub-12 mueve dos semifinales y dos consolaciones, con un origen cambiado.
- Tres supresiones. Dos consolaciones Sub-11 y una Sub-12. Conservadas en el archivo de reversión cuando se aplique la transacción.
- Los 145 partidos se reparten en 17, 66 y 62 por día. Se mantienen los nueve campos y las equivalencias de Portmany y Kiko Serra.

[Diferencias fila a fila](diferencias.json) · [Inventario](inventario.json) · [Referencia alojada leída antes del cambio](referencia-140.json)

## Incidencias para la decisión de la organización

- **Carga confirmada nueva.** CD Puig d’en Valls Sub-11 y AD Penya Independent Sub-12 juegan cuatro partidos de grupo el 28 de diciembre, frente al límite previo de tres.
- **Incidencias confirmadas heredadas.** Las finales Sub-9 y Sub-10 de Sant Rafel 2 se solapan un minuto si se agota la reserva de penaltis. El descanso de SD Portmany B Infantil el día 28 sigue siendo de diez minutos. Hay siete transiciones de tres minutos libres frente al margen de calentamiento de cinco.
- **Rutas posibles.** 38 combinaciones de partidos del CD Génova presentan solapamiento o margen insuficiente según las reservas y los tiempos de traslado del modelo. Cinco aparecen como nuevas o alteradas en la comparación. El control de CE Cide no encontró partidos posibles a las 15:30 del día 29.
- **Condiciones previas.** 36 filas quedan fuera de las franjas anteriores usadas por la auditoría. El total coincide con el calendario anterior, aunque cuatro filas aparecen nuevas o alteradas. Tres finales se celebran fuera de las sedes indicadas en la planificación anterior. Estos resultados son un contraste con esas condiciones, no una modificación del Excel.
- Los datos detallan solapamientos, descansos, equipamientos de campo, rutas potenciales y reservas. Se usan 39 minutos para fútbol 7/8 y 43 para fútbol 11, turnos de referencia de 45 y 50 minutos, reservas de ocho minutos para eliminatorias y doce para finales, y cinco minutos libres entre ocupaciones.

[Auditoría comparada con números de fila del Excel](auditoria.json)

## Pruebas y alcance

- PostgreSQL desechable completó 145 partidos en cada rama A, B y C. Por rama se verificaron las dos semifinales y las siete consolaciones condicionales, las 11 clasificaciones, los ganadores y perdedores por penaltis y la conservación de horas y campos.
- Se cotejaron las 145 filas tras ejecutar la migración local. La reversión recuperó las 140 filas y los 51 equipos exactos. El ensayo cubre los rechazos por referencia de proyecto y cambio posterior.
- Las once sesiones concurrentes se ensayaron por HTTP en un banco aparte de PostgreSQL, con autenticación simulada e inventario histórico. Se verificaron aislamiento, reautenticación, reenvíos y autoría. Queda pendiente su comprobación HTTPS con el inventario de 145 cuando se autorice la integración.
- Chromium comprobó los 145 partidos, los nueve campos, ambas fichas nuevas y la navegación a eliminatorias a 390, 820 y 1440 px, en cinco idiomas. También se pasó una regresión de navegador con el inventario de 140 a 390 px.
- 89 pruebas Node y 33 Python superadas.
- El planificador integrado consulta el inventario instalado. La edición y la reoptimización siguen limitadas al escenario histórico compatible. El calendario oficial de 145 queda en consulta.
- Las cuentas, asignaciones, secretos, permisos, políticas y el CSS del selector de hora quedan fuera del cambio.

[Pruebas PostgreSQL](pruebas-postgresql.txt) · [Calificación técnica de cada incidencia](auditoria.json)

## Reproducción y orden de integración

1. Ejecutar `python docs/certificacion/calendario-145/preparar.py RUTA_EXCEL docs/certificacion/calendario-145/referencia-140.json` y luego `python docs/certificacion/calendario-145/generar_sql.py`.
2. Ensayar con `bash docs/certificacion/calendario-145/ensayar.sh`. Utiliza exclusivamente PostgreSQL local en 127.0.0.1:55439. Requiere los binarios de PostgreSQL y las dependencias Python del proyecto. Para Chromium, ejecutar `TROFEU_CALENDAR_145=1 node tests/propuesta-a-browser.cjs`.
3. Tras autorización expresa, desplegar primero el código compatible con ambos inventarios en Render privado. Verificar los 140 partidos actuales por HTTPS.
4. Custodiar un respaldo verificado. Ejecutar [la transacción](aplicar-145.sql) exclusivamente en preproducción. La referencia de proyecto, la huella previa de los partidos y la ausencia de actividad deportiva se comprueban con las tablas bloqueadas.
5. Cotejar 145 partidos, 53 equipos, seis categorías, nueve campos y las huellas de cuentas, asignaciones y permisos. Verificar por HTTPS los perfiles operativos. Mantener el acceso privado.
6. Si procede y el nuevo inventario sigue sin actividad, ejecutar [la reversión](revertir-145.sql). Si detecta cambios posteriores o datos vinculados a los nuevos equipos, aborta y exige conciliación. El punto de restauración de la aplicación es el tag `trofeu-restauracion-calendario-140`, commit `6fa75177557137680a974eed3fa4bde61fdce5f3`, despliegue Render `dep-dch4lt5g1s2s73ban7s0`.
