-- Requiere copia verificada y autorización. Solo antes de actividad.
begin;
set local lock_timeout='8s';
lock table public.matches,public.match_events,public.players,public.group_qualifications,
  public.field_assignments,public.venues,public.pitches,public.trofeu_content,
  trofeu_private.workspace,trofeu_private.incidents in share row exclusive mode;
do $guard$
begin
  if (select count(*) from public.matches)<>146
     or exists (select 1 from public.matches where status<>'scheduled' or scoring_mode<>'manual'
                or num_nonnulls(home_score,away_score,home_penalties,away_penalties)>0
                or home_fair_play<>0 or away_fair_play<>0)
     or exists (select 1 from public.players)
     or exists (select 1 from public.match_events)
     or exists (select 1 from public.group_qualifications)
     or exists (select 1 from public.trofeu_content)
     or exists (select 1 from trofeu_private.incidents)
     or exists (select 1 from public.field_assignments where pitch_id in
                ('putxet-0','josep-0','rafel-0','canto-0','canto-1','canto-2')) then
    raise exception 'Existen datos de operación. Conserva los registros y utiliza recuperación selectiva.';
  end if;
end $guard$;
update public.matches m set kickoff_at=a.kickoff_at,pitch_id=a.pitch_id,venue=a.venue,updated_at=a.updated_at
from trofeu_private.initial_schedule a where a.id=m.id;
delete from public.pitches where id in ('putxet-0','josep-0','rafel-0','canto-0','canto-1','canto-2');
delete from public.venues where id='canto';
drop policy worker_matches on public.matches;
revoke all on public.matches from trofeu_worker;
drop policy worker_events on public.match_events;
revoke all on public.match_events from trofeu_worker;
drop policy worker_players on public.players;
revoke all on public.players from trofeu_worker;
drop policy worker_roles on public.user_roles;
revoke all on public.user_roles from trofeu_worker;
drop policy worker_fields on public.field_assignments;
revoke all on public.field_assignments from trofeu_worker;
drop policy worker_groups on public.group_qualifications;
revoke all on public.group_qualifications from trofeu_worker;
drop policy worker_pitches on public.pitches;
revoke all on public.pitches from trofeu_worker;
drop policy worker_categories on public.categories;
revoke all on public.categories from trofeu_worker;
drop policy worker_teams on public.teams;
revoke all on public.teams from trofeu_worker;
drop policy worker_venues on public.venues;
revoke all on public.venues from trofeu_worker;
drop table public.trofeu_content;
-- Copy historical evidence before removing the operational schema.
create schema trofeu_release_archive;
revoke all on schema trofeu_release_archive from public,anon,authenticated,trofeu_worker;
create table trofeu_release_archive.history as select * from trofeu_private.history;
create table trofeu_release_archive.published_versions as select * from trofeu_private.published_versions;
alter table trofeu_release_archive.history enable row level security;
alter table trofeu_release_archive.published_versions enable row level security;
do $archive$
begin
  if to_regclass('trofeu_private.match_audit') is not null then
    create table trofeu_release_archive.match_audit as select * from trofeu_private.match_audit;
    alter table trofeu_release_archive.match_audit enable row level security;
  end if;
end $archive$;
revoke all on all tables in schema trofeu_release_archive from public,anon,authenticated,trofeu_worker;
drop schema trofeu_private cascade;
revoke usage on schema public from trofeu_worker;
drop role trofeu_worker;
grant INSERT on public.players to authenticated;
grant UPDATE on public.players to authenticated;
grant DELETE on public.players to authenticated;
grant INSERT on public.matches to authenticated;
grant UPDATE on public.matches to authenticated;
grant DELETE on public.matches to authenticated;
grant INSERT on public.match_events to authenticated;
grant INSERT on public.field_assignments to authenticated;
grant UPDATE on public.field_assignments to authenticated;
grant DELETE on public.field_assignments to authenticated;
grant execute on function public.assign_knockout_teams(p_category_id text) to authenticated;
CREATE OR REPLACE FUNCTION public.can_manage_match(p_match_id text)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
    SELECT auth.uid() IS NOT NULL
    AND EXISTS (
        SELECT 1
        FROM public.matches m
        WHERE m.id = p_match_id
        AND (
            public.is_admin()
            OR (
                EXISTS (
                    SELECT 1
                    FROM public.user_roles r
                    WHERE r.user_id = auth.uid()
                    AND r.role = 'field_operator'
                )
                AND EXISTS (
                    SELECT 1
                    FROM public.field_assignments a
                    WHERE a.user_id = auth.uid()
                    AND a.pitch_id = m.pitch_id
                )
            )
        )
    );
$function$;
grant execute on function public.cancel_match_event(p_event_id uuid) to authenticated;
grant execute on function public.confirm_group_qualification(p_category_id text, p_group_name text, p_team_ids text[]) to authenticated;
grant execute on function public.operator_add_event(p_match_id text, p_team_id text, p_event_type text, p_minute integer, p_request_id uuid) to authenticated;
grant execute on function public.operator_match_status(p_match_id text, p_status text, p_home_penalties integer, p_away_penalties integer) to authenticated;
commit;
