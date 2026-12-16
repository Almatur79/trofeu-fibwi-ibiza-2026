# Revisión del panel privado desde iPhone

- Control de competición. Filtros adaptados y nombres completos junto al selector. El inicio exige confirmar los equipos y la apertura del acta a 0–0.
- Clasificaciones. Las posiciones se numeran al completar el grupo y resolver los empates. El estado provisional y la ausencia de partidos quedan señalados. Se conservan las reglas deportivas y el cálculo de Sub-11.
- Responsables. Las nueve asignaciones se cargan al entrar y se presentan con denominaciones operativas ordenadas por campo.
- Incidencias. Formulario con horas diferenciadas, validación, confirmación y un único registro aunque se reenvíe la misma incidencia del mismo usuario. Incorporar el cierre al borrador sigue siendo una acción separada.
- Equipaciones. Formulario directo y dos imágenes independientes. La eliminación de una imagen guardada requiere confirmación. El guardado rechaza revisiones antiguas.
- Comité. Las decisiones pendientes se separan de las excepcionales. El resumen de confirmación muestra el partido, el equipo, la causa, la referencia, el marcador resultante y el alcance deportivo. Se mantienen los permisos y el historial.

## Verificación

Chromium completó los seis recorridos a 320, 375, 390, 430, 820 y 1440 px. Las escrituras del navegador usaron una API de ensayo. El ensayo complementario sobre PostgreSQL desechable usó el servidor de la aplicación con autenticación simulada. Probó dos solicitudes concurrentes para la misma incidencia, la subida, sustitución y retirada de ambas equipaciones, la revisión obsoleta, la resolución auditada del Comité, once sesiones operativas y las restricciones por campo. También completó el calendario de 140 partidos en las tres ramas de Sub-11. Se superaron 89 pruebas Node y 33 Python.

[Registro local](panel-iphone-pruebas.jsonl) · [Capturas](capturas/panel-iphone)

La descarga de WebKit devolvió HTTP 403. Queda pendiente la segunda revisión en Safari desde un iPhone físico y la prueba del selector nativo con la fototeca o Archivos.

## Reversión

El tag `trofeu-restauracion-panel-iphone` fija el commit anterior `cd6d744193d1acc755eb01317e9998cdd1656909`. En el servicio privado se puede recuperar mediante Rollback del despliegue `dep-dcgrv1avcj2c73ee3f2g`. Verificar `/healthz` y la exigencia de invitación en portada y API. El cambio no introduce migraciones.
