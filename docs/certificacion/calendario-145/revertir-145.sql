BEGIN;
SET LOCAL lock_timeout='10s';
SET LOCAL TIME ZONE 'UTC';
LOCK TABLE public.matches, public.teams, public.match_events, public.group_qualifications,
  trofeu_private.workspace, trofeu_private.scores, trofeu_private.official,
  trofeu_private.corrections IN SHARE ROW EXCLUSIVE MODE;
DO $gate$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
 IF EXISTS(SELECT 1 FROM public.matches WHERE status<>'scheduled' OR home_score IS NOT NULL OR away_score IS NOT NULL)
   OR EXISTS(SELECT 1 FROM public.match_events) OR EXISTS(SELECT 1 FROM public.group_qualifications)
   OR EXISTS(SELECT 1 FROM trofeu_private.scores) OR EXISTS(SELECT 1 FROM trofeu_private.official)
   OR EXISTS(SELECT 1 FROM trofeu_private.corrections) THEN
   RAISE EXCEPTION 'Actividad deportiva detectada. Se requiere conciliación';
 END IF;
END
$gate$;

DO $verify$
DECLARE relation regclass;
DECLARE occupied boolean;
BEGIN
 FOR relation IN SELECT to_regclass(name) FROM unnest(ARRAY[
   'public.players','public.coaches','public.team_kits','trofeu_private.team_crests','public.roster_import_audit'
 ]) AS r(name) LOOP
   IF relation IS NOT NULL THEN
     EXECUTE format('LOCK TABLE %s IN SHARE ROW EXCLUSIVE MODE',relation);
     EXECUTE format('SELECT EXISTS(SELECT 1 FROM %s WHERE team_id IN (%L,%L))',relation,'u11-penya-independent','u12-penya-independent') INTO occupied;
     IF occupied THEN RAISE EXCEPTION 'Datos nuevos en %. Se requiere conciliación',relation; END IF;
   END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM public.teams WHERE id IN ('u11-penya-independent','u12-penya-independent') AND (crest_url IS NOT NULL OR photo_url IS NOT NULL)) THEN
   RAISE EXCEPTION 'Imágenes nuevas. Se requiere conciliación';
 END IF;
 IF (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) FROM public.matches m) IS DISTINCT FROM (SELECT matches_after FROM trofeu_calendario_145_reversion.checks) THEN
   RAISE EXCEPTION 'El calendario posterior cambió. Se requiere conciliación';
 END IF;
END
$verify$;
DELETE FROM public.matches WHERE id IN ('grupo-u11-b-u11-08--u11-penya-independent','grupo-u11-b-u11-10--u11-penya-independent','grupo-u11-b-u11-09--u11-penya-independent','grupo-u11-b-u11-07--u11-penya-independent','grupo-u12-a-u12-03--u12-penya-independent','grupo-u12-a-u12-04--u12-penya-independent','grupo-u12-a-u12-01--u12-penya-independent','grupo-u12-a-u12-02--u12-penya-independent');
UPDATE public.matches m SET category_id=s.category_id,phase=s.phase,group_name=s.group_name,home_team_id=s.home_team_id,away_team_id=s.away_team_id,home_source=s.home_source,away_source=s.away_source,kickoff_at=s.kickoff_at,venue=s.venue,pitch_id=s.pitch_id,updated_at=s.updated_at
  FROM trofeu_calendario_145_reversion.matches_before s WHERE m.id=s.id AND m.id IN ('oficial-052','oficial-045','oficial-100','oficial-101','oficial-106','oficial-107','oficial-109','oficial-110','oficial-125','u12-sf1','u12-sf2','oficial-102','oficial-103');
INSERT INTO public.matches SELECT * FROM trofeu_calendario_145_reversion.matches_before WHERE id IN ('oficial-115','oficial-126','oficial-138');
DELETE FROM public.teams WHERE id IN ('u11-penya-independent','u12-penya-independent');
DO $verify$
BEGIN
 IF (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) FROM public.matches m) IS DISTINCT FROM 'e82feeab0500e446c9882b6dbf83b9b3' OR (SELECT count(*) FROM public.teams)<>51 THEN
   RAISE EXCEPTION 'La reversión no reprodujo el estado de partida';
 END IF;
END
$verify$;
COMMIT;
