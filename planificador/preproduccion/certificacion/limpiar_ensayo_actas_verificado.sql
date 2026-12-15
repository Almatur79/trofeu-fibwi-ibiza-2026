BEGIN;
SET LOCAL lock_timeout='8s';
LOCK TABLE public.matches, public.match_events, trofeu_private.match_events,
 trofeu_private.workspace, trofeu_private.scores, trofeu_private.history IN SHARE ROW EXCLUSIVE MODE;
LOCK TABLE public.teams, public.pitches, public.user_roles, public.field_assignments, trofeu_private.field_assignments, auth.users, trofeu_private.match_audit, trofeu_reversion_140.cert_actas_1215_base, trofeu_reversion_140.cert_actas_1215_scope IN SHARE MODE;
DO $exact$
BEGIN
 IF (select jsonb_build_object('public.teams',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.teams t),'public.pitches',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.pitches t),'public.user_roles',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.user_roles t),'public.field_assignments',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.field_assignments t),'trofeu_private.field_assignments',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.field_assignments t),'auth.users',(select md5(coalesce(string_agg(id::text,E'\n' order by id::text),'')) from auth.users t))) IS DISTINCT FROM '{"auth.users":"475f37fc76c845c45bdf83292a7320e4","public.teams":"72e341a268503f9ea8ab1b84cef8cec9","public.pitches":"23e2909ba0142272484a42ddf65650c0","public.user_roles":"a6a7fc9eb263d78bd7943104190642c7","public.field_assignments":"7f279f4395e61e281792ed74bc7192a4","trofeu_private.field_assignments":"d41d8cd98f00b204e9800998ecf8427e"}'::jsonb
 OR (select jsonb_build_object('public.matches',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.matches t),'public.match_events',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.match_events t),'trofeu_private.match_events',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.match_events t),'trofeu_private.scores',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.scores t),'trofeu_private.workspace',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.workspace t),'trofeu_private.history',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.history t),'trofeu_private.match_audit',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.match_audit t),'trofeu_reversion_140.cert_actas_1215_base',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_reversion_140.cert_actas_1215_base t),'trofeu_reversion_140.cert_actas_1215_scope',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_reversion_140.cert_actas_1215_scope t))) IS DISTINCT FROM '{"public.matches":"526b37d09129811d9be28893ff92935b","public.match_events":"bc2768c167f162d18a042e5e0bbf47f3","trofeu_private.scores":"c1c977e8a6999c66314429009aad9b9e","trofeu_private.history":"e1cb2140d1d1f8641237eb06469bdfb1","trofeu_private.workspace":"9b3e578a3fd60c27d459050251b84444","trofeu_private.match_audit":"3a8631ba26326ef460e8a6060c32eded","trofeu_private.match_events":"7f7a938aa2e2ccc03ef4a92830680e08","trofeu_reversion_140.cert_actas_1215_base":"13e8cb9e5e2d9c215d4c1121bf2c847c","trofeu_reversion_140.cert_actas_1215_scope":"21c9d8caf913fecc9057cc083778d978"}'::jsonb
 OR (select count(*) validas from trofeu_reversion_140.cert_actas_1215_scope a join public.matches m on a.id=m.id join trofeu_reversion_140.cert_actas_1215_base b on b.id=a.id join public.match_events e on e.id=a.event_id and e.match_id=a.id join trofeu_private.match_events p on p.match_id=a.id and p.id='cert-20261215-acta-'||a.id join trofeu_private.scores s on s.id=a.id
where to_jsonb(m)-array['status','home_score','away_score','scoring_mode','updated_at']=to_jsonb(b)-array['status','home_score','away_score','scoring_mode','updated_at']
and m.status=case when a.id='oficial-001' then 'halftime' else 'live' end and m.home_score=1 and m.away_score=0 and m.scoring_mode='events'
and m.updated_at between '2026-12-15 06:30:27+00' and '2026-12-15 06:30:39+00'
and e.team_id=b.home_team_id and e.event_type='goal' and e.minute=4 and e.player_id is null and e.cancelled_at is null and e.cancelled_by is null and e.request_id=e.id
and e.created_at between '2026-12-15 06:30:27+00' and '2026-12-15 06:30:31+00'
and p.payload::jsonb @> jsonb_build_object('id',p.id,'match_id',a.id,'team_id',b.home_team_id,'event_type','goal','minute',4,'player_id',null,'cancelled_at',null,'created_at',e.created_at)
and s.payload::jsonb=(select jsonb_object_agg(k,to_jsonb(m)->k) from unnest(array['status','home_score','away_score','scoring_mode','updated_at','home_fair_play','away_fair_play','home_penalties','away_penalties']) k)) <> 9 THEN
  RAISE EXCEPTION 'El estado bajo bloqueo difiere del ensayo verificado. Limpieza cancelada';
 END IF;
END $exact$;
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
DO $post$
BEGIN
 IF (select jsonb_build_object('public.teams',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.teams t),'public.pitches',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.pitches t),'public.user_roles',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.user_roles t),'public.field_assignments',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from public.field_assignments t),'trofeu_private.field_assignments',(select md5(coalesce(string_agg(to_jsonb(t)::text,E'\n' order by to_jsonb(t)::text),'')) from trofeu_private.field_assignments t),'auth.users',(select md5(coalesce(string_agg(id::text,E'\n' order by id::text),'')) from auth.users t))) IS DISTINCT FROM '{"auth.users":"475f37fc76c845c45bdf83292a7320e4","public.teams":"72e341a268503f9ea8ab1b84cef8cec9","public.pitches":"23e2909ba0142272484a42ddf65650c0","public.user_roles":"a6a7fc9eb263d78bd7943104190642c7","public.field_assignments":"7f279f4395e61e281792ed74bc7192a4","trofeu_private.field_assignments":"d41d8cd98f00b204e9800998ecf8427e"}'::jsonb
 OR EXISTS (SELECT FROM public.match_events) OR EXISTS (SELECT FROM trofeu_private.match_events)
 OR EXISTS (SELECT FROM trofeu_private.scores) THEN
  RAISE EXCEPTION 'Inventario o alcance posterior inesperado. Limpieza cancelada';
 END IF;
END $post$;
COMMIT;
