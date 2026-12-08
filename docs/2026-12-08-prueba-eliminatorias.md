# Simulacro reversible de eliminatorias
Preproducción, categoría u9, contexto JWT de superadmin simulado en transacción.
Semifinal A: u9-01 vs u9-02, 1-1 (4-3). Semifinal B: u9-03 vs u9-04, 0-2.
Se llamó dos veces a assign_knockout_teams('u9'). Resultado final: u9-01 vs u9-04, PASS; tercer puesto: u9-02 vs u9-03, PASS.
La respuesta SQL no mostró los contadores de ambas llamadas: idempotencia estricta pendiente de verificar. No prueba automatismo desde interfaz ni autenticación real. ROLLBACK.
