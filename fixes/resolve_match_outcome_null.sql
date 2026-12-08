-- Corrección aplicada en preproducción; no ejecutar en producción sin autorización.
DO $fix$
DECLARE d text;
BEGIN
 SELECT pg_get_functiondef('public.resolve_match_outcome(text,text)'::regprocedure) INTO d;
 IF strpos(d, 'WHEN p_outcome IS NULL OR p_outcome NOT IN') > 0 THEN RETURN; END IF;
 IF strpos(d, 'WHEN p_outcome NOT IN') = 0 THEN RAISE EXCEPTION 'Unexpected function definition'; END IF;
 EXECUTE replace(d, 'WHEN p_outcome NOT IN', 'WHEN p_outcome IS NULL OR p_outcome NOT IN');
END $fix$;
-- Prueba reversible: ganador local por penaltis, perdedor, NULL e inválido: 4/4 correctos.
