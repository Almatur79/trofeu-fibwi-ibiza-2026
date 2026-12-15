BEGIN;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
END
$guard$;
CREATE FUNCTION trofeu_private.roster_existing(p_team text)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $function$
BEGIN
 IF auth.uid() IS NULL OR NOT EXISTS (
   SELECT 1 FROM public.user_roles WHERE user_id=auth.uid() AND role='superadmin'
 ) THEN
   RAISE EXCEPTION 'Acceso no autorizado' USING ERRCODE='42501';
 END IF;
 RETURN jsonb_build_object(
   'players', COALESCE((
     SELECT jsonb_agg(to_jsonb(p) ORDER BY p.shirt_number)
     FROM (SELECT team_id, full_name, shirt_number FROM public.players WHERE team_id=p_team) p
   ), '[]'::jsonb),
   'coaches', COALESCE((
     SELECT jsonb_agg(to_jsonb(c) ORDER BY c.full_name, c.role)
     FROM (SELECT team_id, full_name, role FROM public.coaches WHERE team_id=p_team) c
   ), '[]'::jsonb)
 );
END
$function$;
REVOKE ALL ON FUNCTION trofeu_private.roster_existing(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION trofeu_private.roster_existing(text) TO trofeu_worker;
COMMIT;
