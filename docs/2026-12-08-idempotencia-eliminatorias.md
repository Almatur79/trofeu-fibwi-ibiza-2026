# Idempotencia de eliminatorias
Prueba reversible en preproducción, contexto superadmin simulado. Dos semifinales ficticias, final y tercer puesto. Primera llamada assign_knockout_teams('u9'): 2 filas actualizadas. Segunda llamada: 0 filas actualizadas. PASS. ROLLBACK. No certifica concurrencia entre sesiones ni automatismo de interfaz.
