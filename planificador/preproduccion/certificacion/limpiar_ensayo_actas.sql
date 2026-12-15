BEGIN;
SET LOCAL lock_timeout='8s';
LOCK TABLE public.matches, public.match_events, trofeu_private.match_events,
 trofeu_private.workspace, trofeu_private.scores IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb'
   OR (SELECT count(*) FROM trofeu_reversion_140.cert_actas_1215_base)<>140
   OR EXISTS(SELECT 1 FROM public.match_events e
             WHERE NOT EXISTS (SELECT 1 FROM trofeu_reversion_140.cert_actas_1215_scope a WHERE a.id=e.match_id AND a.event_id=e.id))
   OR EXISTS(SELECT 1 FROM trofeu_private.match_events e
             WHERE NOT EXISTS (SELECT 1 FROM trofeu_reversion_140.cert_actas_1215_scope a WHERE a.id=e.match_id AND e.id='cert-20261215-acta-'||a.id))
   OR EXISTS(SELECT 1 FROM trofeu_private.scores s
             WHERE NOT EXISTS (SELECT 1 FROM trofeu_reversion_140.cert_actas_1215_scope a WHERE a.id=s.id)) THEN
   RAISE EXCEPTION 'Datos ajenos al ensayo. No se realizará la limpieza';
 END IF;
END
$guard$;
DELETE FROM public.match_events e USING trofeu_reversion_140.cert_actas_1215_scope a
 WHERE e.match_id=a.id AND e.id=a.event_id;
DELETE FROM trofeu_private.match_events e USING trofeu_reversion_140.cert_actas_1215_scope a
 WHERE e.match_id=a.id AND e.id='cert-20261215-acta-'||a.id;
DELETE FROM trofeu_private.scores e USING trofeu_reversion_140.cert_actas_1215_scope a
 WHERE e.id=a.id;
UPDATE public.matches m SET status=b.status,scoring_mode=b.scoring_mode,
 home_score=b.home_score,away_score=b.away_score,home_fair_play=b.home_fair_play,away_fair_play=b.away_fair_play,
 home_penalties=b.home_penalties,away_penalties=b.away_penalties,updated_at=b.updated_at
FROM trofeu_reversion_140.cert_actas_1215_base b JOIN trofeu_reversion_140.cert_actas_1215_scope a ON a.id=b.id
WHERE m.id=b.id AND to_jsonb(m)<>to_jsonb(b);
DO $guard$
BEGIN
 IF EXISTS((SELECT * FROM public.matches EXCEPT SELECT * FROM trofeu_reversion_140.cert_actas_1215_base)
   UNION ALL (SELECT * FROM trofeu_reversion_140.cert_actas_1215_base EXCEPT SELECT * FROM public.matches)) THEN
   RAISE EXCEPTION 'La reversión no reproduce todos los partidos originales';
 END IF;
END
$guard$;
UPDATE trofeu_private.workspace SET revision=revision+1 WHERE id=1;
INSERT INTO trofeu_private.history(revision,actor,action)
SELECT revision,'certificacion-preprod','Reversión de actas de ensayo 2026-12-15' FROM trofeu_private.workspace WHERE id=1;
COMMIT;
