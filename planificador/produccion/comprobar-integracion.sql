begin read only;
select count(*) as publicados from public.matches where kickoff_at is not null;
select revision,published is not null as publicada from trofeu_private.workspace;
select n.nspname,count(*) as tablas,bool_and(c.relrowsecurity) as rls
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where n.nspname='trofeu_private' and c.relkind='r'
group by n.nspname;
do $guard$
declare r text;
begin
  foreach r in array array['anon','authenticated'] loop
    if has_schema_privilege(r,'trofeu_private','usage')
      or has_table_privilege(r,'public.matches','insert,update,delete')
      or has_table_privilege(r,'public.match_events','insert,update,delete')
      or has_table_privilege(r,'public.trofeu_content','insert,update,delete')
      or has_function_privilege(r,'public.operator_add_event(text,text,text,integer,uuid)','execute')
      or has_function_privilege(r,'public.operator_match_status(text,text,integer,integer)','execute')
      or has_function_privilege(r,'public.cancel_match_event(uuid)','execute')
      or has_function_privilege(r,'public.confirm_group_qualification(text,text,text[])','execute')
      or has_function_privilege(r,'public.assign_knockout_teams(text)','execute') then
        raise exception 'Se detectó una ruta alternativa de escritura para %',r;
    end if;
  end loop;
end $guard$;
commit;
