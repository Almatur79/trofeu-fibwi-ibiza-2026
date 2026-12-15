BEGIN;
SET LOCAL lock_timeout='8s';
LOCK TABLE public.matches, public.match_events, trofeu_private.match_events,
 trofeu_private.workspace, trofeu_private.scores IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb'
   OR (SELECT count(*) FROM public.matches)<>140
   OR EXISTS(SELECT 1 FROM public.matches WHERE status<>'scheduled' OR home_score IS NOT NULL OR away_score IS NOT NULL)
   OR EXISTS(SELECT 1 FROM public.match_events) OR EXISTS(SELECT 1 FROM trofeu_private.match_events)
   OR EXISTS(SELECT 1 FROM trofeu_private.scores) OR EXISTS(SELECT 1 FROM trofeu_private.official) THEN
   RAISE EXCEPTION 'Proyecto, inventario o estado previos incompatibles con la prueba de actas';
 END IF;
END
$guard$;
CREATE TABLE trofeu_reversion_140.cert_actas_1215_base AS TABLE public.matches;
CREATE TABLE trofeu_reversion_140.cert_actas_1215_scope AS
SELECT DISTINCT ON (pitch_id) id,pitch_id,
 extensions.uuid_generate_v5('2eaa151a-835a-4da5-8cee-47ce4cab3640'::uuid,'event:cert-20261215-acta-'||id) event_id
FROM public.matches WHERE phase='group' AND home_team_id IS NOT NULL AND away_team_id IS NOT NULL
ORDER BY pitch_id,id COLLATE "C";
DO $guard$
BEGIN
 IF (SELECT count(*) FROM trofeu_reversion_140.cert_actas_1215_scope)<>9 THEN
   RAISE EXCEPTION 'No hay un partido reversible por pista';
 END IF;
END
$guard$;
COMMIT;
