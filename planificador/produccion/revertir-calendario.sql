-- Reversión completa antes de comenzar la competición. Requiere autorización.
begin;
set local lock_timeout='8s';
set local statement_timeout='60s';
lock table public.venues, public.pitches, public.matches, public.match_events,
           public.group_qualifications, public.field_assignments in share row exclusive mode;
do $guard$
begin
    if (select count(*) from public.matches)<>146
       or (select count(*) from trofeu_release.before_calendar)<>146
       or (select count(*) from public.matches m join trofeu_release.candidate c using(id)
           where (m.kickoff_at,m.pitch_id,m.venue)=(c.kickoff_at,c.pitch_id,c.venue)
             and m.status='scheduled' and m.scoring_mode='manual'
             and num_nonnulls(m.home_score,m.away_score,m.home_penalties,m.away_penalties)=0
             and m.home_fair_play=0 and m.away_fair_play=0)<>146
       or exists(select 1 from public.match_events)
       or exists(select 1 from public.group_qualifications)
       or exists (select 1 from public.field_assignments
                  where pitch_id in ('putxet-0','josep-0','rafel-0','canto-0','canto-1','canto-2')) then
        raise exception 'Hay actividad o cambios posteriores. Conserva los datos y revisa la reversión.';
    end if;
end
$guard$;
update public.matches m set kickoff_at=b.kickoff_at,pitch_id=b.pitch_id,venue=b.venue,updated_at=b.updated_at
from trofeu_release.before_calendar b where b.id=m.id;
delete from public.pitches where id in ('putxet-0','josep-0','rafel-0','canto-0','canto-1','canto-2');
delete from public.venues where id='canto';
drop table trofeu_release.before_calendar, trofeu_release.candidate;
drop schema trofeu_release;
commit;
