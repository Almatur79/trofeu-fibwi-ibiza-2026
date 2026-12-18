begin;
set local lock_timeout='2s';
do $$ begin
  if (select project_ref from trofeu_private.preprod_identity where id=1) is distinct from 'xlazediodcplxnkusakb' then
    raise exception 'Se requiere la identidad de preproducción';
  end if;
end $$;
create schema trofeu_awards;
revoke all on schema trofeu_awards from public,anon,authenticated,service_role;
grant usage on schema trofeu_awards to trofeu_worker;

create table trofeu_awards.votes (
 id uuid primary key default gen_random_uuid(),
 match_id text not null,
 voter_team_id text not null,
 player_id uuid not null,
 actor uuid not null,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(),
 unique(match_id,voter_team_id)
);
create index awards_votes_player on trofeu_awards.votes(player_id);
create table trofeu_awards.winners (
 category_id text primary key,
 player_id uuid not null,
 votes integer not null check(votes>0),
 actor uuid not null,
 confirmed_at timestamptz not null default now()
);
alter table trofeu_awards.votes enable row level security;
alter table trofeu_awards.winners enable row level security;
revoke all on all tables in schema trofeu_awards from public,anon,authenticated,service_role;
create policy worker_votes on trofeu_awards.votes for all to trofeu_worker using(true) with check(true);
create policy worker_winners on trofeu_awards.winners for all to trofeu_worker using(true) with check(true);
grant select,insert,update on trofeu_awards.votes,trofeu_awards.winners to trofeu_worker;

create function trofeu_awards.validate_vote() returns trigger
language plpgsql security invoker set search_path=pg_catalog as $$
declare fixture public.matches%rowtype;
begin
 select * into fixture from public.matches where id=new.match_id for share;
 if not found or fixture.status <> 'finished' or fixture.home_team_id is null or fixture.away_team_id is null
    or fixture.home_team_id=fixture.away_team_id
    or new.voter_team_id not in (fixture.home_team_id,fixture.away_team_id) then
    raise exception 'Partido o equipo votante no válido' using errcode='23514';
 end if;
 if not exists(
   select 1 from public.user_roles u where u.user_id=new.actor and
     (u.role in ('admin','superadmin','competition') or
       (u.role='field_operator' and exists(
         select 1 from public.field_assignments a where a.user_id=u.user_id and a.pitch_id=fixture.pitch_id)))
 ) then
   raise exception 'El usuario no puede gestionar este partido' using errcode='23514';
 end if;
 if not exists(
   select 1 from public.players p join public.teams t on t.id=p.team_id
   where p.id=new.player_id and t.category_id=fixture.category_id
   and p.team_id=case when new.voter_team_id=fixture.home_team_id then fixture.away_team_id else fixture.home_team_id end
 ) then
    raise exception 'El jugador debe pertenecer al equipo rival y a la categoría' using errcode='23514';
 end if;
 if tg_op='UPDATE' then
   if (old.id,old.match_id,old.voter_team_id,old.created_at) is distinct from
      (new.id,new.match_id,new.voter_team_id,new.created_at) then
     raise exception 'La identidad del voto es inmutable' using errcode='23514';
   end if;
   new.updated_at=clock_timestamp();
 end if;
 return new;
end $$;
revoke all on function trofeu_awards.validate_vote() from public,anon,authenticated,service_role;
grant execute on function trofeu_awards.validate_vote() to trofeu_worker;
create trigger validate_vote before insert or update on trofeu_awards.votes
for each row execute function trofeu_awards.validate_vote();

-- If a fixture is subsequently reopened, or a roster/fixture is corrected, its
-- now-ineligible votes are excluded without blocking normal sports operations.
create view trofeu_awards.valid_votes with (security_invoker=true) as
 select v.*,m.category_id,p.shirt_number,p.full_name,p.team_id,t.name as team_name
 from trofeu_awards.votes v join public.matches m on m.id=v.match_id
 join public.players p on p.id=v.player_id join public.teams t on t.id=p.team_id
 where m.status='finished' and t.category_id=m.category_id
 and ((v.voter_team_id=m.home_team_id and p.team_id=m.away_team_id)
   or (v.voter_team_id=m.away_team_id and p.team_id=m.home_team_id))
 and m.home_team_id<>m.away_team_id;
grant select on trofeu_awards.valid_votes to trofeu_worker;
commit;
