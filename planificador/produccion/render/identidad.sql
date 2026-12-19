-- Run only through the confirmed production project connection after approval.
-- Bootstrap is intentionally separate from service startup and data transfer.
begin;
set local lock_timeout='3s';
do $$
begin
  if to_regnamespace('trofeu_private') is null then
    raise exception 'Falta el esquema operativo revisado';
  end if;
  if to_regclass('trofeu_private.preprod_identity') is not null then
    raise exception 'No se permite marcar como producción una base de preproducción';
  end if;
end $$;
create table trofeu_private.production_identity(
  id integer primary key check(id=1),
  project_ref text not null check(project_ref='jhuxoubelvwdeipqahry')
);
insert into trofeu_private.production_identity values(1,'jhuxoubelvwdeipqahry');
alter table trofeu_private.production_identity enable row level security;
revoke all on trofeu_private.production_identity from public,anon,authenticated,service_role;
grant select on trofeu_private.production_identity to trofeu_worker;
create policy production_identity_worker on trofeu_private.production_identity
  for select to trofeu_worker using(true);
commit;
