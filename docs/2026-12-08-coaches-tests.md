# Pruebas de entrenadores
Preproducción: JWT de superadmin simulado, SET LOCAL ROLE authenticated. Inserción ficticia correcta, published=false por defecto. Segunda transacción: duplicado con diferencias de mayúsculas rechazado mediante ON CONFLICT DO NOTHING; count=1. Ambas transacciones con ROLLBACK. Pendiente acceso negativo con otros roles, autenticación real e importación atómica.
