-- Ejecutar solo en una copia que tenga datos de operación. Solo lectura.
begin read only;
do $guard$
begin
  if (select count(*) from public.matches)<>146
     or (select count(*) from public.teams)<>51
     or (select count(*) from public.categories)<>6
     or (select count(*) from public.venues)<>6 then
    raise exception 'Inventario inesperado';
  end if;
  if exists (
    select 1 from trofeu_private.scores s cross join lateral (select s.payload::jsonb p) x
    left join public.matches m on m.id=s.id
    where m.id is null or (m.status,m.home_score,m.away_score,m.home_penalties,m.away_penalties,
        m.home_fair_play,m.away_fair_play,m.scoring_mode,m.updated_at)
      is distinct from (x.p->>'status',(x.p->>'home_score')::int,(x.p->>'away_score')::int,
        (x.p->>'home_penalties')::int,(x.p->>'away_penalties')::int,
        coalesce((x.p->>'home_fair_play')::int,0),coalesce((x.p->>'away_fair_play')::int,0),
        x.p->>'scoring_mode',(x.p->>'updated_at')::timestamptz)
  ) then raise exception 'Marcadores privados y publicados distintos'; end if;
  if exists (
    select 1 from public.matches m
    where status='finished' and phase<>'group'
          and (home_team_id is null or away_team_id is null or home_team_id=away_team_id
            or home_score is null or away_score is null
            or (home_score=away_score and (home_penalties is null or away_penalties is null
                or home_penalties=away_penalties
                or greatest(home_penalties,away_penalties)>5 and abs(home_penalties-away_penalties)<>1)))
  ) then raise exception 'Eliminatoria cerrada con resultado inconsistente'; end if;
  if (select count(*) from public.match_events)<>(select count(*) from trofeu_private.match_events)
     or exists (select request_id from public.match_events group by request_id having count(*)>1)
  then raise exception 'Actas divergentes o peticiones duplicadas'; end if;
  if exists (
    select 1 from (select distinct on(match_id) match_id,after_state from trofeu_private.match_audit order by match_id,id desc) a
    left join public.matches m on m.id=a.match_id
    where to_jsonb(m) is distinct from a.after_state
  ) then raise exception 'Última entrada de auditoría distinta de la ficha vigente'; end if;
end $guard$;
select (select count(*) from public.matches where status='finished') as finalizados,
       (select count(*) from public.match_events) as eventos,
       (select count(*) from trofeu_private.match_audit) as cambios_auditados,
       (select count(*) from trofeu_private.published_versions) as versiones,
       (select count(*) from trofeu_private.corrections) as rectificaciones;
commit;
