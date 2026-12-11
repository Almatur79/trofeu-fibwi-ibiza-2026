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
ROLLBACK;
