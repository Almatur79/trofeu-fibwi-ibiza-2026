begin;
set local lock_timeout='8s';
-- La política qualifications_admin_read limita las lecturas a admin/superadmin.
revoke truncate, references, trigger on public.group_qualifications from anon, authenticated;
grant select on public.group_qualifications to authenticated;
commit;
