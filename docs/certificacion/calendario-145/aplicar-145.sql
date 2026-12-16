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
BEGIN
 IF (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) FROM public.matches m) IS DISTINCT FROM 'e82feeab0500e446c9882b6dbf83b9b3'
    OR (SELECT count(*) FROM public.teams)<>51 THEN
   RAISE EXCEPTION 'Inventario previo distinto de la referencia auditada';
 END IF;
END
$verify$;
CREATE SCHEMA trofeu_calendario_145_reversion;
REVOKE ALL ON SCHEMA trofeu_calendario_145_reversion FROM PUBLIC, anon, authenticated, trofeu_worker;
CREATE TABLE trofeu_calendario_145_reversion.matches_before AS SELECT * FROM public.matches;
CREATE TABLE trofeu_calendario_145_reversion.checks AS SELECT ''::text AS matches_after;
REVOKE ALL ON ALL TABLES IN SCHEMA trofeu_calendario_145_reversion FROM PUBLIC, anon, authenticated, trofeu_worker;

INSERT INTO public.teams(id,category_id,group_name,name) VALUES
('u11-penya-independent','u11','B','AD Penya Independent'),
('u12-penya-independent','u12','A','AD Penya Independent');

CREATE TEMP TABLE calendar_145_stage AS SELECT id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,kickoff_at,venue,pitch_id FROM public.matches WITH NO DATA;
INSERT INTO calendar_145_stage(id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,kickoff_at,venue,pitch_id) VALUES
('oficial-052','u11','group','B','u11-07','u11-09',NULL,NULL,'2026-12-28T12:20:00+01:00','Sant Rafel 1','rafel1'),
('oficial-045','u11','group','A','u11-05','u11-04',NULL,NULL,'2026-12-28T13:10:00+01:00','Sant Rafel 2','rafel2'),
('oficial-100','u11','consolation',NULL,NULL,NULL,'BR:5B|3C|4A','BR:2C|5B|4C','2026-12-29T13:00:00+01:00','Kiko Serra 1','kiko1'),
('oficial-101','u11','consolation',NULL,NULL,NULL,'BR:3B|2A|3B','BR:3C|2C|2A','2026-12-29T13:00:00+01:00','Kiko Serra 2','kiko2'),
('oficial-106','u11','consolation',NULL,NULL,NULL,'BR:4B|4C|5B','BR:4C|4A|3A','2026-12-29T14:00:00+01:00','Kiko Serra 1','kiko1'),
('oficial-107','u11','consolation',NULL,NULL,NULL,'BR:2B|3B|5A','BR:3A|3A|2B','2026-12-29T14:00:00+01:00','Kiko Serra 2','kiko2'),
('oficial-109','u11','consolation',NULL,NULL,NULL,'BR:2C|2C|4C','BR:4A|4B|2A','2026-12-29T15:00:00+01:00','Kiko Serra 1','kiko1'),
('oficial-110','u11','consolation',NULL,NULL,NULL,'BR:3C|5A|3C','BR:5A|3C|4B','2026-12-29T15:00:00+01:00','Kiko Serra 2','kiko2'),
('oficial-125','u11','consolation',NULL,NULL,NULL,'BR:4C|2A|3C','BR:3A|4C|3A','2026-12-29T17:00:00+01:00','Kiko Serra 1','kiko1'),
('u12-sf1','u12','semifinal',NULL,NULL,NULL,'1A','2B','2026-12-29T12:20:00+01:00','Putxet 1','putxet1'),
('u12-sf2','u12','semifinal',NULL,NULL,NULL,'2A','1B','2026-12-29T12:20:00+01:00','Putxet 2','putxet2'),
('oficial-102','u12','consolation',NULL,NULL,NULL,'5A','5B','2026-12-29T13:10:00+01:00','Putxet 1','putxet1'),
('oficial-103','u12','consolation',NULL,NULL,NULL,'4A','4B','2026-12-29T13:10:00+01:00','Putxet 2','putxet2'),
('grupo-u11-b-u11-08--u11-penya-independent','u11','group','B','u11-penya-independent','u11-08',NULL,NULL,'2026-12-28T09:50:00+01:00','Sant Rafel 2','rafel2'),
('grupo-u11-b-u11-10--u11-penya-independent','u11','group','B','u11-penya-independent','u11-10',NULL,NULL,'2026-12-28T13:10:00+01:00','Sant Rafel 1','rafel1'),
('grupo-u11-b-u11-09--u11-penya-independent','u11','group','B','u11-penya-independent','u11-09',NULL,NULL,'2026-12-28T15:50:00+01:00','Sant Rafel 1','rafel1'),
('grupo-u11-b-u11-07--u11-penya-independent','u11','group','B','u11-penya-independent','u11-07',NULL,NULL,'2026-12-29T10:40:00+01:00','Kiko Serra 1','kiko1'),
('grupo-u12-a-u12-03--u12-penya-independent','u12','group','A','u12-penya-independent','u12-03',NULL,NULL,'2026-12-28T09:00:00+01:00','Kiko Serra 1','kiko1'),
('grupo-u12-a-u12-04--u12-penya-independent','u12','group','A','u12-penya-independent','u12-04',NULL,NULL,'2026-12-28T10:40:00+01:00','Kiko Serra 1','kiko1'),
('grupo-u12-a-u12-01--u12-penya-independent','u12','group','A','u12-penya-independent','u12-01',NULL,NULL,'2026-12-28T15:50:00+01:00','Kiko Serra 1','kiko1'),
('grupo-u12-a-u12-02--u12-penya-independent','u12','group','A','u12-penya-independent','u12-02',NULL,NULL,'2026-12-28T17:30:00+01:00','Kiko Serra 1','kiko1');
UPDATE public.matches m SET category_id=s.category_id,phase=s.phase,group_name=s.group_name,home_team_id=s.home_team_id,away_team_id=s.away_team_id,home_source=s.home_source,away_source=s.away_source,kickoff_at=s.kickoff_at,venue=s.venue,pitch_id=s.pitch_id,updated_at=clock_timestamp()
  FROM calendar_145_stage s WHERE m.id=s.id AND m.id IN ('oficial-052','oficial-045','oficial-100','oficial-101','oficial-106','oficial-107','oficial-109','oficial-110','oficial-125','u12-sf1','u12-sf2','oficial-102','oficial-103');
DELETE FROM public.matches WHERE id IN ('oficial-115','oficial-126','oficial-138');
INSERT INTO public.matches(id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,kickoff_at,venue,pitch_id)
 SELECT id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,kickoff_at,venue,pitch_id FROM calendar_145_stage WHERE id IN ('grupo-u11-b-u11-08--u11-penya-independent','grupo-u11-b-u11-10--u11-penya-independent','grupo-u11-b-u11-09--u11-penya-independent','grupo-u11-b-u11-07--u11-penya-independent','grupo-u12-a-u12-03--u12-penya-independent','grupo-u12-a-u12-04--u12-penya-independent','grupo-u12-a-u12-01--u12-penya-independent','grupo-u12-a-u12-02--u12-penya-independent');

DO $verify$
BEGIN
 IF (SELECT count(*) FROM public.matches)<>145 OR (SELECT count(*) FROM public.teams)<>53
   OR (SELECT count(DISTINCT pitch_id) FROM public.matches)<>9
   OR (SELECT count(DISTINCT category_id) FROM public.matches)<>6
   OR EXISTS(SELECT 1 FROM calendar_145_stage s LEFT JOIN public.matches m USING (id)
             WHERE m.id IS NULL OR (to_jsonb(m)-ARRAY['status','updated_at','scoring_mode','home_score','away_score','home_penalties','away_penalties','home_fair_play','away_fair_play']) IS DISTINCT FROM to_jsonb(s)) THEN
   RAISE EXCEPTION 'Falló la verificación posterior de los partidos';
 END IF;
END
$verify$;
UPDATE trofeu_calendario_145_reversion.checks SET matches_after=(SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) FROM public.matches m);
COMMIT;
