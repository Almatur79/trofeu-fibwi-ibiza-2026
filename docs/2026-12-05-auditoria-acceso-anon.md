# Auditoría de acceso anónimo — 2026-12-05
Solo preproducción. Sin cambios de datos ni calendario.

```sql
select tablename,rowsecurity from pg_tables where schemaname='public' order by tablename;
select role,count(*) from public.user_roles group by role;
begin; set local role anon;
select (select count(*) from public.players) visible_players,(select count(*) from public.user_roles) visible_roles,(select count(*) from public.field_assignments) visible_assignments,(select count(*) from public.match_events) visible_events,(select count(*) from public.matches) visible_matches;
rollback;
```
Resultados observados: 11/11 tablas públicas con RLS habilitado; un único registro de rol superadmin; acceso anónimo: jugadores 0, roles 0, asignaciones 0, eventos 0, partidos 146 (escenario histórico). Políticas de players restringidas a is_admin() para authenticated y trofeu_worker; no política anon. No se consultaron nombres. Los recuentos cero no prueban aislamiento con datos ficticios poblados. Pendiente prueba de seis roles, permisos por campo, RPC y backend worker. package.json en raíz devolvió 404; no implica ausencia de repositorio. Estado NO APTO hasta completar certificación. Nuevo escenario previsto 141, sin modificar calendario.
