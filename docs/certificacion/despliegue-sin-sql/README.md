# Preproducción privada sin migraciones

La revisión usa el catálogo alojado existente. Se verificaron en lectura la identidad `xlazediodcplxnkusakb`, las tablas de operación, la revisión de equipaciones y los permisos de lectura de la cuenta técnica. Había 146 partidos de ensayo y cero jugadores, técnicos y eventos. Huella del inventario alojado antes del despliegue: `35e984efac166a7d4a9c1e21395ac7ae`.

| Disponible sin aplicar SQL | Reservado para una operación posterior |
| --- | --- |
| Recuperación y reenvío de actas, comprobación de penaltis en la webapp, lectura del catálogo existente, clasificaciones y validación de la vista previa de plantillas. El despliegue arranca con el inventario actual del entorno privado. | Alta de las dos pistas Kiko Serra, incorporación del calendario de 140 partidos y cambios en las RPC SQL de penaltis e importación. La RPC de importación sigue en la revisión alojada. |

El Dockerfile de Render conserva su punto de entrada, que valida el entorno privado y la identidad de Supabase. El despliegue está limitado al servicio existente, con plan Free, despliegue manual y DB sin cambios. La versión anterior de reversión es `a66f1129a643a18fd29de0c325c7dddf064b2427`.

## Evidencia ejecutada

- Node: 106 pruebas superadas. Python: 25 unitarias y 12 del motor deportivo.
- HTTP/SQLite: torneo histórico de 146 partidos, cero discrepancias. HTTP/PostgreSQL aislado: 143 partidos derivados, seis roles, dos actas simultáneas y cero discrepancias. El ensayo PostgreSQL utiliza la estructura local de certificación. La comprobación del esquema alojado se hizo aparte en solo lectura.
- Docker: imagen de Render construida. OR-Tools resolvió un modelo desde esa imagen con la red deshabilitada.
- Copia de ensayo desde Codex Cloud: `pg_dump -Fc`, restauración transaccional mediante `pg_restore --exit-on-error --single-transaction` en otra base local, 146 partidos y 51 equipos con huellas iguales, y comprobación de las tablas de operación. La copia de ensayo se eliminó tras verificarla.

## Copia de preproducción desde la nube

El mismo entorno de Codex Cloud puede ejecutar los clientes de PostgreSQL sin instalar programas en el ordenador del organizador ni contratar otro servicio. Para obtener un respaldo real se requiere una conexión TLS verificada al Session pooler del proyecto de pruebas, inyectada por un canal de secretos, con permisos de lectura suficientes para un volcado completo. El conector disponible permite consultas SQL de catálogo, pero no ofrece acceso de cliente para `pg_dump`. No se generó una copia del Supabase alojado.

Verificar primero la marca de identidad y el alcance de los datos. Crear el volcado en almacenamiento privado, cifrarlo antes de transferirlo y conservar su SHA-256. Restaurar en una base desechable y cotejar recuentos, huellas y permisos. Para una recuperación integral, tratar Auth, roles globales y Storage según el alcance autorizado. La copia verificada en esta intervención corresponde al ensayo local.
