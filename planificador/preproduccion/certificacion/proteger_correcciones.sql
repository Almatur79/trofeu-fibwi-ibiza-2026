DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
 IF EXISTS(SELECT 1 FROM public.players) OR EXISTS(SELECT 1 FROM public.coaches) THEN
   RAISE EXCEPTION 'Hay plantillas que requieren conciliación previa';
 END IF;
END
$guard$;
CREATE SCHEMA trofeu_reversion_correcciones;
REVOKE ALL ON SCHEMA trofeu_reversion_correcciones FROM PUBLIC, anon, authenticated, trofeu_worker;
CREATE TABLE trofeu_reversion_correcciones.funciones AS
SELECT oid::regprocedure::text AS firma, pg_get_functiondef(oid) AS definicion, proacl AS acl, proowner AS propietario
FROM pg_proc
WHERE oid IN ('public.resolve_match_outcome(text,text)'::regprocedure,
              'public.operator_match_status(text,text,integer,integer)'::regprocedure,
              'public.import_roster(text,text,jsonb,jsonb)'::regprocedure);
CREATE TABLE trofeu_reversion_correcciones.permisos AS
SELECT oid::regclass::text AS tabla, relacl AS acl
FROM pg_class WHERE oid IN ('public.players'::regclass,'public.coaches'::regclass);
