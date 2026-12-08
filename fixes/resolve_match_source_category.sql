-- Aplicado y verificado en preproducción. No ejecutar en producción sin autorización.
DO $fix$
DECLARE d text;
BEGIN
 SELECT pg_get_functiondef('public.resolve_match_source(text,text)'::regprocedure) INTO d;
 IF strpos(d,'AND category_id = p_category_id) THEN RETURN NULL;') > 0 THEN RETURN; END IF;
 IF strpos(d,'RETURN public.resolve_match_outcome(')=0 THEN RAISE EXCEPTION 'Unexpected definition'; END IF;
 EXECUTE replace(d,'RETURN public.resolve_match_outcome(','IF NOT EXISTS (SELECT 1 FROM public.matches WHERE id = substring(p_source FROM 3) AND category_id = p_category_id) THEN RETURN NULL; END IF; RETURN public.resolve_match_outcome(');
END $fix$;
-- Pruebas reversibles: W/L misma categoría correctos, W/L categoría distinta bloqueados. 4/4 PASS.
