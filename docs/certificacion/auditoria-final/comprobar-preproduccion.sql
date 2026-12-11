-- Solo lectura. Ejecutar contra xlazediodcplxnkusakb.
BEGIN READ ONLY;
SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1;
SELECT count(*) AS partidos, md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) AS huella
FROM public.matches m;
SELECT to_regclass('public.team_kits') AS esquema_equipaciones,
       position('trofeu_private.players' IN pg_get_functiondef('public.import_roster(text,text,jsonb,jsonb)'::regprocedure))>0 AS dorsal_en_acta,
       position('THEN CONTINUE' IN pg_get_functiondef('public.import_roster(text,text,jsonb,jsonb)'::regprocedure))>0 AS reimportacion_normalizada,
       has_table_privilege('authenticated','public.coaches','INSERT') AS insercion_directa_tecnicos,
       has_table_privilege('anon','public.players','SELECT') AS lectura_directa_anonima,
       has_table_privilege('trofeu_worker',to_regclass('public.team_kits'),'INSERT') AS escritura_interna_equipaciones;
SELECT proname, has_function_privilege('authenticated',oid,'EXECUTE') AS disponible_por_api
FROM pg_proc
WHERE pronamespace='public'::regnamespace
  AND proname IN ('operator_add_event','operator_match_status','confirm_group_qualification','assign_knockout_teams','import_roster')
ORDER BY proname;
SELECT position('greatest(home_penalties, away_penalties) > 5' IN
                pg_get_functiondef('public.resolve_match_outcome(text,text)'::regprocedure)) > 0 AS resolver_penaltis,
       position('greatest(p_home_penalties, p_away_penalties) > 5' IN
                pg_get_functiondef('public.operator_match_status(text,text,integer,integer)'::regprocedure)) > 0 AS cerrar_penaltis;
SELECT id FROM public.matches
WHERE phase <> 'group' AND status = 'finished' AND home_score = away_score
  AND (home_penalties IS NULL OR away_penalties IS NULL
       OR home_penalties NOT BETWEEN 0 AND 99 OR away_penalties NOT BETWEEN 0 AND 99
       OR home_penalties = away_penalties
       OR (greatest(home_penalties, away_penalties) > 5
           AND abs(home_penalties::bigint - away_penalties::bigint) <> 1))
ORDER BY id;
ROLLBACK;
