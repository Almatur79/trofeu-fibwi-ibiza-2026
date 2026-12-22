BEGIN;
SET LOCAL lock_timeout = '2s';

-- Dirección confirmó la publicación de los nombres de este lote.
-- Los dorsales de nuevas altas permanecen privados hasta acreditar su alcance.
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1)
    IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
  RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
END
$guard$;

ALTER TABLE public.players ADD COLUMN public_name_only boolean NOT NULL DEFAULT false;

DO $release$
DECLARE
  approved_teams text[] := ARRAY[
    'u9-04','u9-02','u10-ol','u10-02','u10-03','u10-01',
    'u11-02','u11-03','u11-04','u11-01','u11-05','u11-08','u11-11','u11-12',
    'u12-02','u12-04','u12-07','inf-04','cad-01','cad-02','cad-08'
  ];
  changed_players integer;
  changed_coaches integer;
BEGIN
  UPDATE public.players SET public_name_only = true
   WHERE team_id = ANY(approved_teams) AND published = false;
  GET DIAGNOSTICS changed_players = ROW_COUNT;
  UPDATE public.coaches SET published = true
   WHERE team_id = ANY(approved_teams) AND published = false;
  GET DIAGNOSTICS changed_coaches = ROW_COUNT;
  IF changed_players <> 214 OR changed_coaches <> 51 THEN
    RAISE EXCEPTION 'El lote difiere de los recuentos autorizados';
  END IF;
END
$release$;

COMMIT;
