-- Revertir antes de registrar resultados, actas, plantillas o nuevas equipaciones.
BEGIN;
SET LOCAL lock_timeout='8s';
SELECT pg_advisory_xact_lock(861629140);
LOCK TABLE public.matches, public.teams, public.match_events, public.players, public.coaches,
 public.roster_import_audit, public.team_kits, public.group_qualifications, trofeu_private.workspace,
 trofeu_private.scores, trofeu_private.official IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
 IF EXISTS (SELECT 1 FROM public.matches WHERE status<>'scheduled' OR home_score IS NOT NULL OR away_score IS NOT NULL)
   OR EXISTS (SELECT 1 FROM public.match_events) OR EXISTS (SELECT 1 FROM public.players)
   OR EXISTS (SELECT 1 FROM public.coaches) OR EXISTS (SELECT 1 FROM public.roster_import_audit)
   OR EXISTS (SELECT 1 FROM public.group_qualifications) OR EXISTS (SELECT 1 FROM trofeu_private.scores)
   OR EXISTS (SELECT 1 FROM trofeu_private.official) OR EXISTS (SELECT 1 FROM public.team_kits k
       WHERE NOT EXISTS (SELECT 1 FROM trofeu_reversion_140.teams t WHERE t.id=k.team_id)) THEN
   RAISE EXCEPTION 'Hay actividad nueva. Conciliar antes de revertir.';
 END IF;
END
$guard$;
DELETE FROM public.matches;
INSERT INTO public.teams SELECT * FROM trofeu_reversion_140.teams
ON CONFLICT(id) DO UPDATE SET name=excluded.name,group_name=excluded.group_name,
 crest_url=excluded.crest_url,photo_url=excluded.photo_url;
DELETE FROM public.teams t WHERE NOT EXISTS(SELECT 1 FROM trofeu_reversion_140.teams a WHERE a.id=t.id);
INSERT INTO public.matches SELECT * FROM trofeu_reversion_140.matches;
UPDATE trofeu_private.workspace w SET draft=a.draft,published=a.published,revision=w.revision+1
FROM trofeu_reversion_140.workspace a WHERE a.id=w.id;
DO $guard$
BEGIN
 IF (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY m.id)) FROM public.matches m)
    IS DISTINCT FROM (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY m.id)) FROM trofeu_reversion_140.matches m) THEN
   RAISE EXCEPTION 'Huella de reversión incorrecta';
 END IF;
END
$guard$;
COMMIT;
