-- Comprobación de inventario y seguridad. Solo lecturas.
begin read only;
select (select count(*) from public.matches) as partidos,
       (select count(*) from public.matches where kickoff_at is not null) as con_hora,
       (select count(*) from public.teams) as equipos,
       (select count(*) from public.categories) as categorias,
       (select count(*) from public.venues) as sedes,
       (select count(*) from public.pitches) as terrenos,
       (select count(*) from public.match_events) as eventos,
       (select count(*) from public.group_qualifications) as clasificaciones;
select role,count(*) from public.user_roles group by role order by role;
select role,
       has_table_privilege(role,'public.group_qualifications','TRUNCATE') as mantenimiento,
       has_table_privilege(role,'public.group_qualifications','SELECT') as lectura_sujeta_a_rls
from (values ('anon'),('authenticated')) r(role);
select id,kickoff_at at time zone 'Europe/Madrid' as hora_ibiza,pitch_id
from public.matches where phase='final' order by kickoff_at,id;
commit;
