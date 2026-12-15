BEGIN;
SET LOCAL lock_timeout='8s';
LOCK TABLE public.players, public.coaches, trofeu_private.players, public.roster_import_audit
 IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb'
  OR (SELECT count(*) FROM public.players WHERE team_id='u11-02' AND shirt_number=99
      AND full_name='Ensayo Excel 20261215 Jugador' AND published=false)<>1
  OR (SELECT count(*) FROM public.coaches WHERE team_id='u11-02' AND role='Entrenador'
      AND full_name='Ensayo Excel 20261215 Técnico' AND published=false)<>1
  OR (SELECT count(*) FROM trofeu_private.players p JOIN public.players u ON u.team_id=p.team
      AND u.id::text=p.payload::jsonb->>'public_id'
      WHERE p.id='u11-02-99' AND u.full_name='Ensayo Excel 20261215 Jugador'
      AND p.payload::jsonb->>'full_name'=u.full_name)<>1
  OR (SELECT count(*) FROM public.players)<>1
  OR (SELECT count(*) FROM public.coaches)<>1
  OR (SELECT count(*) FROM trofeu_private.players)<>1
  OR (SELECT count(*) FROM public.roster_import_audit WHERE team_id='u11-02'
      AND players_inserted=1 AND coaches_inserted=1)<>1
  OR (SELECT count(*) FROM public.roster_import_audit WHERE team_id='u11-02'
      AND players_inserted=0 AND coaches_inserted=0)<>1
  OR EXISTS(SELECT FROM public.roster_import_audit WHERE md5(actor_id::text)<>'65e87eb32cf523be2602fda0c65d4db5')
  OR (SELECT count(DISTINCT actor_id) FROM public.roster_import_audit)<>1
  OR EXISTS(SELECT 1 FROM public.roster_import_audit a JOIN auth.users u ON a.actor_id=u.id)
 THEN RAISE EXCEPTION 'Datos fuera del alcance del ensayo. Limpieza cancelada';
 END IF;
END
$guard$;
DELETE FROM trofeu_private.players WHERE id='u11-02-99' AND team='u11-02';
DELETE FROM public.players WHERE team_id='u11-02' AND shirt_number=99
 AND full_name='Ensayo Excel 20261215 Jugador' AND published=false;
DELETE FROM public.coaches WHERE team_id='u11-02' AND role='Entrenador'
 AND full_name='Ensayo Excel 20261215 Técnico' AND published=false;
DO $guard$
BEGIN
 IF EXISTS(SELECT FROM public.players) OR EXISTS(SELECT FROM public.coaches)
    OR EXISTS(SELECT FROM trofeu_private.players)
 THEN RAISE EXCEPTION 'La limpieza no reprodujo el estado anterior';
 END IF;
END
$guard$;
COMMIT;
