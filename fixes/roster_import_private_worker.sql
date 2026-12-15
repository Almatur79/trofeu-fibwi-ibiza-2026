BEGIN;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
  RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
END
$guard$;
GRANT EXECUTE ON FUNCTION public.import_roster(text,text,jsonb,jsonb) TO trofeu_worker;
COMMIT;
