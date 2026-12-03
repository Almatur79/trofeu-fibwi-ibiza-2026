-- Metadatos de seguridad en la copia aislada. Sin filas de usuarios o menores.
begin read only;
select ns.nspname as esquema,t.relname as tabla,t.relrowsecurity as rls,
       has_table_privilege('anon',t.oid,'select') as lectura_anonima,
       has_table_privilege('anon',t.oid,'insert,update,delete,truncate') as escritura_anonima,
       has_table_privilege('authenticated',t.oid,'insert,update,delete,truncate') as escritura_autenticada
from pg_class t join pg_namespace ns on ns.oid=t.relnamespace
where ns.nspname in ('public','trofeu_private') and t.relkind='r'
order by 1,2;
select schemaname,tablename,policyname,roles,cmd
from pg_policies where schemaname in ('public','trofeu_private')
order by 1,2,3;
select n.nspname as esquema,p.proname as funcion,pg_get_function_identity_arguments(p.oid) as argumentos,
       p.prosecdef as definidor,has_function_privilege('anon',p.oid,'execute') as ejecutable_anon,
       has_function_privilege('authenticated',p.oid,'execute') as ejecutable_autenticado
from pg_proc p join pg_namespace n on n.oid=p.pronamespace
where n.nspname in ('public','trofeu_private') and p.prokind='f'
order by 1,2,3;
commit;
