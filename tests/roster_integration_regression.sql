-- Only for a disposable reconstruction. All fixtures and writes roll back.
BEGIN;
INSERT INTO auth.users(id) VALUES ('7a81d97d-2f86-401a-8e69-28498bf26ca1'),('7a81d97d-2f86-401a-8e69-28498bf26ca2');
INSERT INTO public.user_roles(user_id,role) VALUES
 ('7a81d97d-2f86-401a-8e69-28498bf26ca1','superadmin'),('7a81d97d-2f86-401a-8e69-28498bf26ca2','field_operator');
DO $test$
DECLARE
 team record;
 players jsonb;
 coaches jsonb;
 result jsonb;
 before_audit int;
 failure boolean;
BEGIN
 SELECT id,category_id INTO STRICT team FROM public.teams ORDER BY id LIMIT 1;
 players:=jsonb_build_array(jsonb_build_object('team_id',team.id,'category_id',team.category_id,'full_name',E' Persona ficticia\t  Uno ', 'shirt_number',9));
 coaches:=jsonb_build_array(jsonb_build_object('team_id',team.id,'category_id',team.category_id,'full_name','Técnico ficticio','role','Ayudante'));
 IF has_function_privilege('anon','public.import_roster(text,text,jsonb,jsonb)','EXECUTE') OR
    has_table_privilege('anon','public.players','SELECT') OR
    has_table_privilege('authenticated','public.coaches','INSERT') OR
    has_table_privilege('authenticated','public.roster_import_audit','INSERT') THEN
   RAISE EXCEPTION 'Permiso directo inesperado';
 END IF;
 PERFORM set_config('request.jwt.claim.sub','7a81d97d-2f86-401a-8e69-28498bf26ca2',true);
 BEGIN
  PERFORM public.import_roster(team.id,team.category_id,players,coaches);
  RAISE EXCEPTION 'Operador admitido';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
 PERFORM set_config('request.jwt.claim.sub','7a81d97d-2f86-401a-8e69-28498bf26ca1',true);
 SELECT public.import_roster(team.id,team.category_id,players,coaches) INTO result;
 IF result <> '{"players_inserted":1,"coaches_inserted":1}'::jsonb THEN RAISE EXCEPTION 'Primera importación: %',result; END IF;
 IF NOT EXISTS (SELECT 1 FROM public.players p JOIN trofeu_private.players t
      ON t.team=p.team_id AND t.id=p.team_id||'-'||p.shirt_number
      WHERE p.team_id=team.id AND NOT p.published AND p.full_name='Persona ficticia Uno'
      AND t.payload::jsonb->>'public_id'=p.id::text) THEN RAISE EXCEPTION 'Falta dorsal de acta'; END IF;
 UPDATE public.players SET full_name='  Persona   ficticia   Uno  ' WHERE team_id=team.id AND shirt_number=9;
 UPDATE public.coaches SET full_name='  Técnico   ficticio  ' WHERE team_id=team.id;
 SELECT public.import_roster(team.id,team.category_id,players,coaches) INTO result;
 IF result <> '{"players_inserted":0,"coaches_inserted":0}'::jsonb THEN RAISE EXCEPTION 'Reimportación: %',result; END IF;
 SELECT count(*) INTO before_audit FROM public.roster_import_audit WHERE team_id=team.id
     AND actor_id='7a81d97d-2f86-401a-8e69-28498bf26ca1';
 IF before_audit<>2 THEN RAISE EXCEPTION 'Falta auditoría de importación'; END IF;
 failure:=false;
 BEGIN
   PERFORM public.import_roster(team.id,team.category_id,jsonb_set(players,'{0,shirt_number}','10'),
      jsonb_set(coaches,'{0,full_name}','"=1+1"'));
 EXCEPTION WHEN raise_exception THEN failure:=SQLERRM='Técnico inválido';
 END;
 IF NOT failure OR EXISTS (SELECT 1 FROM public.players WHERE team_id=team.id AND shirt_number=10)
        OR (SELECT count(*) FROM public.roster_import_audit WHERE team_id=team.id)<>before_audit THEN
   RAISE EXCEPTION 'La importación inválida no revirtió por completo';
 END IF;
 failure:=false;
 BEGIN
   PERFORM public.import_roster(team.id,team.category_id,jsonb_set(players,'{0,shirt_number}','"9"'),'[]');
 EXCEPTION WHEN raise_exception THEN failure:=SQLERRM='Dorsal inválido';
 END;
 IF NOT failure THEN RAISE EXCEPTION 'Aceptó un dorsal como texto por RPC'; END IF;
 RAISE NOTICE 'Plantilla, privacidad, permisos, auditoría, idempotencia, acta y reversión: comprobados.';
END $test$;
ROLLBACK;
