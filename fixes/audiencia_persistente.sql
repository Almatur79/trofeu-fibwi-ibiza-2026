-- Additive, private and separate from competition data.
begin;
set local lock_timeout = '2s';
do $$
begin
  if (select project_ref from trofeu_private.preprod_identity where id=1) is distinct from 'xlazediodcplxnkusakb' then
    raise exception 'Esta migración requiere la identidad de preproducción';
  end if;
end $$;
create schema trofeu_audience;
revoke all on schema trofeu_audience from public, anon, authenticated, service_role;
grant usage on schema trofeu_audience to trofeu_worker;

create table trofeu_audience.hourly (
  hour bigint not null check (hour>=0),
  channel text not null check (channel in ('demo','technical','public')),
  page text not null check (page in ('home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more')),
  device text not null check (device in ('mobile','tablet','desktop')),
  language text not null check (language in ('es','ca','en','pt','uz')),
  visits integer not null check(visits>0),
  primary key(hour,channel,page,device,language)
);
create table trofeu_audience.visitors (
  day bigint not null check (day>=0),
  channel text not null check (channel in ('demo','technical','public')),
  digest text not null check (digest ~ '^[0-9a-f]{64}$'),
  primary key(day,channel,digest)
);
create table trofeu_audience.presence (
  channel text not null check (channel in ('demo','technical','public')),
  digest text not null check (digest ~ '^[0-9a-f]{64}$'),
  minute bigint not null check (minute>=0),
  primary key(channel,digest)
);
create index on trofeu_audience.presence(minute);
create table trofeu_audience.peaks (
  minute bigint not null check (minute>=0),
  channel text not null check (channel in ('demo','technical','public','all')),
  active integer not null check (active>=0),
  primary key(minute,channel)
);
create table trofeu_audience.batches (
  id uuid primary key,
  minute bigint not null check (minute>=0)
);
create index on trofeu_audience.batches(minute);

do $$
declare relation text;
begin
  foreach relation in array array['hourly','visitors','presence','peaks','batches'] loop
    execute format('alter table trofeu_audience.%I enable row level security',relation);
    execute format('revoke all on trofeu_audience.%I from public,anon,authenticated,service_role',relation);
    execute format('create policy worker_only on trofeu_audience.%I for all to trofeu_worker using (true) with check (true)',relation);
  end loop;
end $$;
grant select,insert,update,delete on trofeu_audience.hourly,trofeu_audience.presence,trofeu_audience.peaks to trofeu_worker;
grant select,insert,delete on trofeu_audience.visitors,trofeu_audience.batches to trofeu_worker;
commit;
