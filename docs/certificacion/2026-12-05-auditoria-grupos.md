# Auditoría de grupos — 2026-12-05

Consulta de solo lectura ejecutada en Supabase preproducción. Sin cambios de calendario.

```sql
with t as (select category_id,group_name,count(*) n from public.teams group by 1,2), m as (select category_id,group_name,count(*) n,count(distinct (least(home_team_id,away_team_id),greatest(home_team_id,away_team_id))) pairs,count(*) filter(where home_team_id is null or away_team_id is null or home_team_id=away_team_id) invalid from public.matches where phase='group' group by 1,2) select t.category_id,t.group_name,t.n teams,t.n*(t.n-1)/2 expected_single_round,m.n matches,m.pairs,m.invalid,public.group_is_complete(t.category_id,t.group_name) complete from t left join m using(category_id,group_name) order by 1,2;
```

Resultados (categoría/grupo: equipos, partidos, parejas únicas): cadete/A 5,10,10; cadete/B 4,6,6; infantil/A 5,10,10; infantil/B 6,15,15; u10/A 4,12,6; u11/A 6,15,15; u11/B 6,15,15; u12/A 4,6,6; u12/B 5,10,10; u9/A 6,15,15. Cero partidos sin participantes o contra sí mismos; todos los grupos devuelven complete=false. No se comprobó pertenencia de cada participante al grupo ni multiplicidad por pareja.

Definiciones SQL revisadas: group_is_complete solo verifica existencia y finalización de partidos registrados, no cobertura del formato; confirm_group_qualification comprueba superadmin, bloqueo transaccional, cardinalidad, unicidad, pertenencia y confirmación previa, pero acepta orden suministrado sin recalcular desempates. Pendiente prueba funcional y validación de reglas. No aplicar una restricción universal de una vuelta: Sub10 histórico tiene 12 encuentros para 6 parejas. Nuevo formato autorizado: cinco equipos y diez partidos de liga por categoría Sub9/Sub10, más cuatro eliminatorias cada una; pendiente calendario definitivo y autorización de importación. Estado NO APTO para certificación integral.
