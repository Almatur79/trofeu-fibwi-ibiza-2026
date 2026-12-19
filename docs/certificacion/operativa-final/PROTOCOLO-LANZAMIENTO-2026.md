# Protocolo de lanzamiento y continuidad

## Versión y autorización

La candidata de preproducción privada es `5cca92c5bfc728c8b89821c14668be0804e53088`, Render `dep-dcj3htgu01pc73b48u10`. Las confirmaciones de pruebas y documentación posteriores no requieren reconstruirla. El punto de restauración inmediato en preproducción es `dep-dcj2r1q9lscs739hue40`. El despliegue oficial requiere autorización expresa de Dirección y una configuración de destino comprobada por separado.

## Antes de autorizar

1. Confirmar con Dirección el inventario vigente, el estado del reglamento y qué plantillas se pueden mostrar. Verificar los resultados oficiales y la privacidad con cuentas de prueba autorizadas.
2. Registrar el SHA, entorno, despliegue anterior y responsables de guardia. Verificar un respaldo reciente y la capacidad de recuperación en una copia aislada. Conservar actas y calendario alternativo sin conexión.
3. En Safari para iPhone, comprobar favorito y giro de pantalla. En Android comprobar el Quiz en dos idiomas y la conservación de la puntuación. En escritorio comprobar Premios e impresión. Un operador debe verificar la asignación de su campo. No registrar actas ficticias.
4. Si el servicio está inactivo antes de una jornada, abrir el enlace privado con margen de al menos diez minutos. Verificar `/healthz`, llegada de los 145 partidos, perfil de Dirección y una lectura de acta del operador. Registrar hora de Ibiza, resultado y tiempos. Una comprobación antes de la jornada basta. Evitar mantener despierto el servicio con sondas continuas.
5. Dirección autoriza la ventana concreta. Tras el despliegue autorizado, verificar salud, calendario certificado, rutas privadas denegadas al público, permisos de dos perfiles y contrastar el marcador. Comprueba Mi Trofeu, Quiz, escudos, fichas y los recursos de emergencia. Si falla una condición, conserva el acceso restringido y activa el procedimiento de incidente.

## Incidencias y reversión

- **429 en calendario.** El usuario conserva la última copia y la aplicación reintenta tras la espera indicada. El operador utiliza su carril privado. No usar la actualización repetida como comprobación.
- **503, error de red o respuesta ambigua al guardar.** Contrastar desde otra conexión y registrar hora, partido e identificador de operación. Consultar el acta antes de reenviar. Reutilizar el identificador original. Si no puede confirmarse, anotar el folio manual y escalar a Dirección.
- **Fallo de permisos, datos incorrectos o errores persistentes tras el despliegue.** Dirección detiene la publicación. En Render, seleccionar el despliegue anterior guardado en la ficha del entorno correspondiente. La restauración de código no cambia actas ni plantillas. Verificar salud, inventario, permisos y actas antes de reabrir el acceso.
- **Posible pérdida o corrupción de base de datos.** Mantener modo manual. Preservar el estado y restaurar el respaldo en una copia aislada. Comparar huellas, cuentas, asignaciones y actas. Conciliar folios a dos personas antes de autorizar cualquier recuperación sobre datos oficiales.
- **Seguimiento.** Registrar en cada incidencia hora de Ibiza y UTC, entorno, despliegue, ruta sin parámetros sensibles, código, latencia y responsable. Comparar los registros de Render con el resultado que recibe el navegador. Escalar de inmediato si una escritura no se confirma o si varias lecturas operativas consecutivas fallan.

[Contingencia y conciliación](CONTINGENCIA.md) · [Paquete de emergencia](Paquete-emergencia.zip) · [Revisión de la candidata](CANDIDATA-2026-12-19.md)
