-- Read-only. Run from a privileged inspection connection. No person records.
begin transaction read only;
select current_database() as database, current_setting('server_version') as server_version;
select n.nspname as schema, c.relname as object, c.relkind as kind,
       c.relrowsecurity as rls, has_table_privilege('anon', c.oid, 'select') as anonymous_read,
       has_table_privilege('authenticated', c.oid, 'select') as direct_authenticated_read
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where n.nspname in ('public','trofeu_private','trofeu_awards')
  and c.relkind in ('r','p','v','m')
order by 1,2;
select schemaname,tablename,policyname,roles,cmd,qual,with_check
from pg_policies where schemaname in ('public','trofeu_private','trofeu_awards')
order by 1,2,3;
select n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) as arguments,
       p.prosecdef as security_definer,
       has_function_privilege('anon',p.oid,'execute') as anonymous_execute,
       has_function_privilege('authenticated',p.oid,'execute') as direct_authenticated_execute
from pg_proc p join pg_namespace n on n.oid=p.pronamespace
where n.nspname in ('public','trofeu_private','trofeu_awards')
order by 1,2,3;
rollback;
