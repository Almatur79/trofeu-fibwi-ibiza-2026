# Protocolo de lanzamiento y continuidad

## Versión y autorización

La candidata activa en preproducción privada es `c320b50377a08b1d1c4cd489cf3a416391750fef`, Render `dep-dcjgqsm1egvs73bjjskg`. El punto de restauración inmediato es `dep-dcjg0ld6e07s73cr9c60` (SHA `75c4eeec`). El despliegue oficial requiere autorización expresa de Dirección y la confirmación del destino. [Matriz de certificación vigente](CIERRE-DESPLIEGUE-PRIVADO.md).

## Antes de autorizar

1. Confirmar con Dirección el inventario vigente, el estado del reglamento y qué plantillas se pueden mostrar. Verificar los resultados oficiales y la privacidad con cuentas de prueba autorizadas.
2. Registrar el SHA, entorno, despliegue anterior y responsables de guardia. Verificar un respaldo reciente y la capacidad de recuperación en una copia aislada. Conservar actas y calendario alternativo sin conexión.
3. Revisar la matriz y repetir una prueba física únicamente si cambia la función que cubre. Dirección ya comprobó **Premios individuales → Ganadores → Imprimir** desde iPhone en la candidata activa. La matriz conserva también las pruebas de iPhone y Android de la candidata anterior y señala su alcance. Las pruebas físicas de la preparación de una jornada son de solo lectura.
4. Si el servicio está inactivo antes de una jornada, abrir el enlace privado con margen de al menos diez minutos. Verificar `/healthz`, llegada de los 145 partidos, perfil de Dirección y una lectura de acta del operador. Registrar hora de Ibiza, resultado y tiempos. Una comprobación antes de la jornada basta. Evitar mantener despierto el servicio con sondas continuas.
5. Dirección autoriza la ventana concreta. Tras el despliegue autorizado, verificar salud, calendario certificado, rutas privadas denegadas al público, permisos de dos perfiles y contrastar el marcador. Comprueba Mi Trofeu, Quiz, escudos, fichas y los recursos de emergencia. Si falla una condición, conserva el acceso restringido y activa el procedimiento de incidente.

## Incidencias y reversión

- **429 en calendario.** El usuario conserva la última copia y la aplicación reintenta tras la espera indicada. El operador utiliza su carril privado. No usar la actualización repetida como comprobación.
- **503, error de red o respuesta ambigua al guardar.** Contrastar desde otra conexión y registrar hora, partido e identificador de operación. Consultar el acta antes de reenviar. Reutilizar el identificador original. Si no puede confirmarse, anotar el folio manual y escalar a Dirección.
- **Fallo de permisos, datos incorrectos o errores persistentes tras el despliegue.** Dirección detiene la publicación. En Render, seleccionar el despliegue anterior guardado en la ficha del entorno correspondiente. La restauración de código no cambia actas ni plantillas. Verificar salud, inventario, permisos y actas antes de reabrir el acceso.
- **Posible pérdida o corrupción de base de datos.** Mantener modo manual. Preservar el estado y restaurar el respaldo en una copia aislada. Comparar huellas, cuentas, asignaciones y actas. Conciliar folios a dos personas antes de autorizar cualquier recuperación sobre datos oficiales.
- **Seguimiento.** Registrar en cada incidencia hora de Ibiza y UTC, entorno, despliegue, ruta sin parámetros sensibles, código, latencia y responsable. Comparar los registros de Render con el resultado que recibe el navegador. Escalar de inmediato si una escritura no se confirma o si varias lecturas operativas consecutivas fallan.

[Contingencia y conciliación](CONTINGENCIA.md) · [Paquete de emergencia](Paquete-emergencia.zip) · [Revisión de la candidata](CANDIDATA-2026-12-19.md)

## Anexo de publicación en infraestructura separada

La versión probada usa un punto de entrada que **rechaza explícitamente el proyecto Supabase de producción**. El Dockerfile histórico de producción no copia `lib/` y sus instrucciones anteriores corresponden a un inventario histórico. Por tanto, ni cambiar la referencia del servicio privado ni utilizar la receta histórica constituye una ruta de publicación certificada.

1. Tras autorización expresa, identificar el dominio y servicio oficiales separados. Verificar que el proyecto de producción puede activarse en el plan autorizado. Exportar las identidades de despliegue y los registros de migraciones sin guardar secretos; confirmar quién tiene acceso de restauración.
2. Preparar en rama separada una receta de producción que conserve el código congelado, copie los recursos de `lib/` y use la pasarela HTTPS. Fijar el destino de Supabase de producción explícitamente, usar TLS verificado y el rol técnico mínimo. Mantener el servicio oficial detrás de control privado hasta superar las comprobaciones. No reutilizar las credenciales de preproducción.
3. Confirmar con lectura autorizada el estado del esquema, los datos, las cuentas y las políticas del destino. Preparar el diferencial específico; abortar si ese diferencial propone eliminar o sobrescribir datos legítimos. Usar copia de seguridad cifrada y restauración probada en destino separado antes de migrar. Rechazar cualquier script antiguo pensado para 140 o 146 partidos.
4. Desplegar la imagen fijada mientras el acceso público sigue cerrado. Verificar salud, los 145 partidos cotejados con el calendario aprobado, los 53 equipos, la privacidad de plantillas, los nueve campos, roles e identidad del proyecto. Probar como Dirección y operador con operaciones de solo lectura y validar que las consultas anónimas a rutas privadas son denegadas.
5. Dirección aprueba la apertura. Habilitar únicamente la vista pública aprobada y publicar el enlace oficial. Confirmar desde una red externa calendario, resultados, Mi Trofeu, Quiz y denegación de premios privados. Registrar SHA, fecha, despliegue, destino, comprobaciones y responsable.
6. Si falla salud, integridad o permisos, volver a cerrar el acceso y restaurar el despliegue anterior documentado. Separar la reversión de código de cualquier recuperación de datos. Con actas en curso, aplicar conciliación manual y no restaurar ni sobrescribir la base activa.

Este anexo aplica si Dirección elige infraestructura de producción separada. Si elige la apertura controlada del servicio ya certificado, seguir el [dictamen de lanzamiento](DICTAMEN-LANZAMIENTO-2026.md) y sus comprobaciones de apertura y reversión. En ambos casos se requiere autorización expresa.
