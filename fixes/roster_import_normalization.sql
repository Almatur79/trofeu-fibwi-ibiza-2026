BEGIN;
CREATE OR REPLACE FUNCTION public.import_roster(p_team text, p_category text, p_players jsonb, p_coaches jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE r jsonb; n integer; nm text; fn text; np integer:=0; nc integer:=0; affected integer;
BEGIN
 IF auth.uid() IS NULL OR NOT EXISTS(SELECT 1 FROM public.user_roles WHERE user_id=auth.uid() AND role='superadmin') THEN RAISE EXCEPTION 'Acceso no autorizado' USING ERRCODE='42501'; END IF;
 IF jsonb_typeof(p_players) IS DISTINCT FROM 'array' OR jsonb_typeof(p_coaches) IS DISTINCT FROM 'array' THEN RAISE EXCEPTION 'Formato incorrecto'; END IF;
 IF jsonb_array_length(p_players)>1000 OR jsonb_array_length(p_coaches)>1000 OR jsonb_array_length(p_players)+jsonb_array_length(p_coaches)=0 THEN RAISE EXCEPTION 'Tamaño incorrecto'; END IF;
 PERFORM 1 FROM public.teams WHERE id=p_team AND category_id=p_category FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Equipo o categoría incorrectos'; END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(p_players) x WHERE jsonb_typeof(x->'shirt_number') IS DISTINCT FROM 'number'
    OR (x->>'shirt_number') !~ '^[1-9][0-9]?$') THEN RAISE EXCEPTION 'Dorsal inválido'; END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(p_players) x GROUP BY (x->>'shirt_number')::integer HAVING count(*)>1) THEN RAISE EXCEPTION 'Dorsal duplicado'; END IF;
 FOR r IN SELECT value FROM jsonb_array_elements(p_players) LOOP
  nm:=btrim(regexp_replace(r->>'full_name','[[:space:]]+',' ','g'));
  n:=(r->>'shirt_number')::integer;
  IF jsonb_typeof(r->'full_name') IS DISTINCT FROM 'string' OR r->>'team_id' IS DISTINCT FROM p_team OR r->>'category_id' IS DISTINCT FROM p_category OR nm IS NULL OR length(nm) NOT BETWEEN 1 AND 150 OR left(nm,1)='=' OR n IS NULL OR n NOT BETWEEN 1 AND 99 THEN RAISE EXCEPTION 'Jugador inválido'; END IF;
  INSERT INTO public.players(id,team_id,full_name,shirt_number,published) VALUES(gen_random_uuid(),p_team,nm,n,false) ON CONFLICT(team_id,shirt_number) DO NOTHING;
  GET DIAGNOSTICS affected=ROW_COUNT; np:=np+affected;
  IF affected=0 AND NOT EXISTS(SELECT 1 FROM public.players WHERE team_id=p_team AND shirt_number=n AND btrim(regexp_replace(full_name,'[[:space:]]+',' ','g'))=nm) THEN RAISE EXCEPTION 'Dorsal ocupado'; END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(p_coaches) x GROUP BY lower(regexp_replace(btrim(x->>'full_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(x->>'role'),'[[:space:]]+',' ','g')) HAVING count(*)>1) THEN RAISE EXCEPTION 'Técnico duplicado'; END IF;
 FOR r IN SELECT value FROM jsonb_array_elements(p_coaches) LOOP
  nm:=btrim(regexp_replace(r->>'full_name','[[:space:]]+',' ','g')); fn:=btrim(regexp_replace(r->>'role','[[:space:]]+',' ','g'));
  IF jsonb_typeof(r->'full_name') IS DISTINCT FROM 'string' OR r->>'team_id' IS DISTINCT FROM p_team OR r->>'category_id' IS DISTINCT FROM p_category OR nm IS NULL OR jsonb_typeof(r->'role') IS DISTINCT FROM 'string' OR fn IS NULL OR length(nm) NOT BETWEEN 1 AND 150 OR length(fn) NOT BETWEEN 1 AND 80 OR left(nm,1)='=' OR left(fn,1)='=' THEN RAISE EXCEPTION 'Técnico inválido'; END IF;
  IF EXISTS(SELECT 1 FROM public.coaches WHERE team_id=p_team
       AND lower(btrim(regexp_replace(full_name,'[[:space:]]+',' ','g')))=lower(nm)
       AND lower(btrim(regexp_replace(role,'[[:space:]]+',' ','g')))=lower(fn)) THEN CONTINUE; END IF;
  INSERT INTO public.coaches(team_id,full_name,role,published) VALUES(p_team,nm,fn,false) ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS affected=ROW_COUNT; nc:=nc+affected;
 END LOOP;
 INSERT INTO trofeu_private.players(id,team,payload)
 SELECT team_id||'-'||shirt_number,team_id,
        jsonb_build_object('id',team_id||'-'||shirt_number,'team_id',team_id,'shirt_number',shirt_number,
                           'full_name',full_name,'public_id',id)::text
 FROM public.players
 WHERE team_id=p_team AND shirt_number IN (SELECT (x->>'shirt_number')::integer FROM jsonb_array_elements(p_players) x)
 ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload;
 INSERT INTO public.roster_import_audit(team_id,actor_id,players_inserted,coaches_inserted) VALUES(p_team,auth.uid(),np,nc);
 RETURN jsonb_build_object('players_inserted',np,'coaches_inserted',nc);
END $function$
;
REVOKE ALL ON FUNCTION public.import_roster(text,text,jsonb,jsonb) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.import_roster(text,text,jsonb,jsonb) TO authenticated;
REVOKE INSERT,UPDATE,DELETE,TRUNCATE ON public.coaches FROM PUBLIC,anon,authenticated;
REVOKE SELECT ON public.players FROM PUBLIC,anon;
-- Reconcile historical successful imports without touching results or the calendar.
INSERT INTO trofeu_private.players(id,team,payload)
SELECT team_id||'-'||shirt_number,team_id,
       jsonb_build_object('id',team_id||'-'||shirt_number,'team_id',team_id,'shirt_number',shirt_number,
                          'full_name',full_name,'public_id',id)::text
FROM public.players WHERE shirt_number BETWEEN 1 AND 99
ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload;
COMMIT;
