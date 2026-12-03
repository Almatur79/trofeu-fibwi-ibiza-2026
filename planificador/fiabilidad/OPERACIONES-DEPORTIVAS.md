# Operaciones que pueden cambiar la clasificación o el cuadro

| Operación | Protección revisada | Prueba |
| --- | --- | --- |
| Cierre o actualización de una acta | Rol y terreno, estado válido, marcador de ambos equipos, revisión y transición válidas. | Estado obsoleto y carrera de actualización. Tanda inválida, marcador parcial, partido cancelado y cruce sin rivales. |
| Anotación de gol, tarjeta o expulsión | Clave de petición, ámbito de campo y validación de secuencia. Solo activos entran al cómputo. | Respuesta perdida tras guarda, repetición desde la misma pestaña, segunda amarilla, expulsión y anulación. |
| Confirmación de clasificación | Dirección, lista completa sin duplicados, orden crudo por reglamento y permutas limitadas al mismo empate. El sorteo exige referencia. | Reordenar puestos ya resueltos se rechazó. Sortear un empate pendiente produjo el orden esperado sin publicar la referencia privada. |
| Reapertura de resultado | Revisión vigente, motivo, registro anterior y examen de todos los cruces dependientes. | Si estaban asignados, se retiró la plaza y volvió al cerrar. Con partido dependiente iniciado o finalizado se rechazó. |
| Resolución técnica | Dirección y referencia; reglas para incomparecencia, equipación e inferioridad; protección de los mismos cruces dependientes. | Siete peticiones inválidas y dos decisiones firmadas. Preservación de ventaja previa y resolución por 3–0. |
| Recalcular y consultar cuadro | Se resuelve una plaza si su origen es válido. En la copia integrada solo se sincronizan cruces cuya acta aún no empezó. El RPC de consulta de asignación devuelve el número de cruces resueltos. | Comparación de participantes en 320.000 cruces matemáticos y 3.200 por HTTP. Competición carece de publicación. |
| Publicación y recuperación de calendario | Distingue borrador y publicación. La escritura normalizada y la revisión se guardan en la misma transacción; los turnos de partidos con actividad se conservan. | Dos revisiones concurrentes, bloqueo manual, cierre de sede y fallo inyectado a mitad de publicación. |
| Escritura directa fuera de la aplicación | La base integrada retira privilegios de escritura y las antiguas RPC de actas a los roles de API. Solo el usuario técnico validado conserva la ruta de escritura prevista. | Inventario RLS y verificación de privilegios. El usuario técnico no puede alterar la auditoría. |

La protección frente a un administrador de base de datos depende de las credenciales de operación, la configuración, las copias y el cotejo de auditoría. Las simulaciones HTTP masivas usaron identidades de prueba y SQLite. Las comprobaciones de concurrencia normalizada, de GoTrue y de RLS se hicieron por separado en PostgreSQL.
