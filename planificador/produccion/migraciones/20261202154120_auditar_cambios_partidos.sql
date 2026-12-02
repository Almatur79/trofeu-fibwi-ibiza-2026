begin;
set local lock_timeout='8s';
create table trofeu_private.match_audit (
    id bigint generated always as identity primary key,
    recorded_at timestamptz not null default clock_timestamp(),
    actor uuid,
    database_user name not null,
    match_id text not null,
    operation text not null check (operation in ('INSERT','UPDATE','DELETE')),
    before_state jsonb,
    after_state jsonb
);
create index match_audit_match_id on trofeu_private.match_audit(match_id,id);
alter table trofeu_private.match_audit enable row level security;
revoke all on trofeu_private.match_audit from public,anon,authenticated,trofeu_worker;
create function trofeu_private.record_match_change() returns trigger
language plpgsql security definer set search_path='' as $audit$
begin
    insert into trofeu_private.match_audit(actor,database_user,match_id,operation,before_state,after_state)
    values (auth.uid(),session_user,coalesce(new.id,old.id),tg_op,
            case when tg_op<>'INSERT' then pg_catalog.to_jsonb(old) end,
            case when tg_op<>'DELETE' then pg_catalog.to_jsonb(new) end);
    return null;
end
$audit$;
revoke all on function trofeu_private.record_match_change() from public,anon,authenticated,trofeu_worker;
create trigger tournament_match_audit
after insert or update or delete on public.matches
for each row execute function trofeu_private.record_match_change();

-- The application can clear the undo payload of a consumed action.
-- It needs no rights to edit the author, action or timestamp.
revoke update,delete on trofeu_private.history from trofeu_worker;
grant update(undo_state) on trofeu_private.history to trofeu_worker;
commit;
