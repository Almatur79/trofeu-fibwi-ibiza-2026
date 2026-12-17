-- Additive migration; no effect on existing competition or audience rows.
begin;
set local lock_timeout = '2s';
do $$
begin
  if (select project_ref from trofeu_private.preprod_identity where id=1) is distinct from 'xlazediodcplxnkusakb' then
    raise exception 'Esta migración requiere la identidad de preproducción';
  end if;
end $$;
create table if not exists trofeu_audience.geo_daily (
  day bigint not null check(day>=0),
  channel text not null check(channel in ('demo','technical','public')),
  page text not null check(page in ('home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more')),
  country text not null check(country ~ '^[A-Z]{2}$'),
  region text not null check(char_length(region)<=80),
  city text not null check(char_length(city)<=80),
  visits integer not null check(visits>0),
  primary key(day,channel,page,country,region,city)
);
alter table trofeu_audience.geo_daily enable row level security;
revoke all on trofeu_audience.geo_daily from public,anon,authenticated,service_role;
create policy worker_only on trofeu_audience.geo_daily for all to trofeu_worker using(true) with check(true);
grant select,insert,update,delete on trofeu_audience.geo_daily to trofeu_worker;
commit;
