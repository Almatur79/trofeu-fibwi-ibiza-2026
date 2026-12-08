# Acceso negativo a entrenadores
Preproducción. Transacción reversible con entrenador ficticio existente y contexto authenticated con UUID ficticio sin rol asignado. Lectura devuelve cero filas (PASS); inserción rechazada por insufficient_privilege (PASS). ROLLBACK. No equivale a prueba de los seis perfiles ni autenticación real.
