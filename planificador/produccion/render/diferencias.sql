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
select table_schema,table_name,ordinal_position,column_name,data_type,udt_schema,udt_name,
       is_nullable,column_default,is_identity,is_generated
from information_schema.columns
where table_schema in ('public','trofeu_private','trofeu_awards')
order by 1,2,3;
select n.nspname as schema,r.relname as relation,c.conname as constraint_name,
       pg_get_constraintdef(c.oid) as definition,c.convalidated as validated
from pg_constraint c join pg_class r on r.oid=c.conrelid
join pg_namespace n on n.oid=r.relnamespace
where n.nspname in ('public','trofeu_private','trofeu_awards')
order by 1,2,3;
select n.nspname as schema,c.relname as relation, role_name,
       has_table_privilege(role_name,c.oid,'select') as can_select,
       has_table_privilege(role_name,c.oid,'insert') as can_insert,
       has_table_privilege(role_name,c.oid,'update') as can_update,
       has_table_privilege(role_name,c.oid,'delete') as can_delete
from pg_class c join pg_namespace n on n.oid=c.relnamespace
cross join pg_roles pr
cross join lateral (select pr.rolname as role_name) roles_to_check
where n.nspname in ('public','trofeu_private','trofeu_awards')
  and c.relkind in ('r','p','v','m')
  and pr.rolname in ('anon','authenticated','service_role','trofeu_worker','trofeu_prod')
order by 1,2,3;
select schemaname,tablename,policyname,roles,cmd,qual,with_check
from pg_policies where schemaname in ('public','trofeu_private','trofeu_awards')
order by 1,2,3;
select n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) as arguments,
       p.prosecdef as security_definer, md5(pg_get_functiondef(p.oid)) as definition_fingerprint,
       has_function_privilege('anon',p.oid,'execute') as anonymous_execute,
       has_function_privilege('authenticated',p.oid,'execute') as direct_authenticated_execute
from pg_proc p join pg_namespace n on n.oid=p.pronamespace
where n.nspname in ('public','trofeu_private','trofeu_awards') and p.prokind in ('f','p')
order by 1,2,3;
rollback;
