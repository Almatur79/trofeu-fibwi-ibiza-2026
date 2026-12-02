-- Solo en una copia reconstruida. Los marcadores sintéticos se revierten al finalizar.
begin;
do $guard$
begin
    if current_database()<>'trofeu_ensayo_produccion' then
        raise exception 'Este ensayo solo admite la base local desechable.';
    end if;
end
$guard$;
create temp table role_test (name text primary key, uid uuid not null);
insert into role_test select r,gen_random_uuid()
from unnest(array['superadmin','admin','competition','field_operator','communication','advertising']) r;
insert into auth.users select uid from role_test;
insert into public.user_roles(user_id,role) select uid,name from role_test;
insert into public.field_assignments(user_id,pitch_id)
select uid,(select pitch_id from public.matches where phase='group' order by id limit 1)
from role_test where name='field_operator';
grant select on role_test to authenticated;
grant usage on schema public to anon,authenticated;
set local role anon;
do $test$
begin
    if (select count(*) from public.matches where kickoff_at is not null)<>146 then
        raise exception 'Calendario público incompleto';
    end if;
    if exists (select 1 from unnest(array['players','match_events','group_qualifications','field_assignments','user_roles']) t
               where has_table_privilege('anon','public.'||t,'SELECT')) then
        raise exception 'Permiso anónimo de lectura privada';
    end if;
    if has_table_privilege('anon','public.group_qualifications','TRUNCATE')
       or has_function_privilege('anon','public.operator_add_event(text,text,text,integer,uuid)','EXECUTE') then
        raise exception 'Permiso anónimo excesivo';
    end if;
end
$test$;
set local role authenticated;
do $test$
declare a record; m record; affected int; foreign_id text;
begin
    select * into m from public.matches where phase='group' order by id limit 1;
    select id into foreign_id from public.matches where pitch_id<>m.pitch_id order by id limit 1;
    for a in select * from role_test loop
        perform set_config('request.jwt.claim.sub',a.uid::text,true);
        if (select count(*) from public.user_roles)<>1 then raise exception 'Roles ajenos visibles'; end if;
        if public.is_admin()<>(a.name in ('admin','superadmin'))
           or public.can_manage_match(m.id)<>(a.name in ('admin','superadmin','field_operator'))
           or public.can_manage_match(foreign_id)<>(a.name in ('admin','superadmin')) then
            raise exception 'Matriz de acceso incorrecta para %',a.name;
        end if;
        update public.matches set status=status where id=m.id;
        get diagnostics affected=row_count;
        if affected<>(case when a.name in ('admin','superadmin') then 1 else 0 end) then
            raise exception 'Escritura fuera de alcance para %',a.name;
        end if;
        raise notice 'Rol % verificado',a.name;
    end loop;
    perform set_config('request.jwt.claim.sub',(select uid::text from role_test where name='field_operator'),true);
    perform public.operator_match_status(m.id,'live');
    perform public.operator_add_event(m.id,m.home_team_id,'goal',8,'816b5a03-b8f6-4f82-a0b8-8adbcb1cf916');
    perform public.operator_add_event(m.id,m.home_team_id,'goal',8,'816b5a03-b8f6-4f82-a0b8-8adbcb1cf916');
    perform public.operator_add_event(m.id,m.home_team_id,'yellow_card',9,'816b5a03-b8f6-4f82-a0b8-8adbcb1cf917');
    if not exists (select 1 from public.matches where id=m.id and home_score=1 and home_fair_play=1) then
        raise exception 'Acta o idempotencia incorrecta';
    end if;
    perform public.cancel_match_event((select id from public.match_events where match_id=m.id and event_type='goal'));
    if not exists (select 1 from public.matches where id=m.id and home_score=0) then
        raise exception 'Anulación no recalculó el marcador';
    end if;
    perform public.operator_match_status(m.id,'finished');
    raise notice 'Acta de campo, evento duplicado rechazado y corrección verificados';
end
$test$;
do $test$
declare g record; m record; resolved integer;
begin
    perform set_config('request.jwt.claim.sub',(select uid::text from role_test where name='superadmin'),true);
    update public.matches set status='finished',home_score=2,away_score=0
        where phase='group' and status='scheduled';
    for g in select category_id,group_name,array_agg(id order by id) as ids
             from public.teams group by category_id,group_name loop
        perform public.confirm_group_qualification(g.category_id,g.group_name,g.ids);
    end loop;
    for g in select id from public.categories loop
        perform public.assign_knockout_teams(g.id);
    end loop;
    for m in select * from public.matches where phase='semifinal' loop
        perform public.operator_match_status(m.id,'live');
        perform public.operator_match_status(m.id,'finished',5,4);
    end loop;
    for g in select id from public.categories loop
        perform public.assign_knockout_teams(g.id);
    end loop;
    select count(*) into resolved from public.matches
    where phase<>'group' and home_team_id is not null and away_team_id is not null;
    if resolved<>32 or (select count(*) from public.matches where phase='final')<>6 then
        raise exception 'Dependencias incompletas: %',resolved;
    end if;
    raise notice '32 cruces y seis finales asignados con las RPC alojadas';
end
$test$;
rollback;
