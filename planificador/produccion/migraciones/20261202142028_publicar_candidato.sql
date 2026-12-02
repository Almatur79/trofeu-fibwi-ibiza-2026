-- Candidato aprobado · SHA-256 dcbd439f1b4877b30cd814d9f937f958f13771da86ebfd8c1754f474db42a342
-- Ejecutar únicamente con autorización, mediante una sesión administrativa.
begin;
set local lock_timeout='8s';
set local statement_timeout='60s';
lock table public.categories, public.teams, public.venues, public.pitches,
           public.matches, public.match_events, public.group_qualifications
  in share row exclusive mode;
create schema trofeu_release;
revoke all on schema trofeu_release from public, anon, authenticated;

create table trofeu_release.candidate (
    id text primary key, category_id text not null, phase text not null,
    group_name text, home_team_id text, away_team_id text, home_source text, away_source text,
    prior_kickoff timestamptz, prior_pitch text, prior_venue text,
    kickoff_at timestamptz not null, pitch_id text not null, venue text not null
);
alter table trofeu_release.candidate enable row level security;
revoke all on trofeu_release.candidate from public, anon, authenticated;

create temp table expected_teams (id text primary key,name text,category_id text,group_name text)
on commit drop;
insert into trofeu_release.candidate (id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,prior_kickoff,prior_pitch,prior_venue,kickoff_at,pitch_id,venue) values
('cad-01-vs-cad-02','cadete','group','A','cad-01','cad-02',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','putxet-0','Es Putxet · F11'),
('cad-01-vs-cad-03','cadete','group','A','cad-01','cad-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:40:00+01:00','canto-0','Can Cantó · F11'),
('cad-01-vs-cad-04','cadete','group','A','cad-01','cad-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:00:00+01:00','canto-0','Can Cantó · F11'),
('cad-01-vs-cad-05','cadete','group','A','cad-01','cad-05',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:00:00+01:00','putxet-0','Es Putxet · F11'),
('cad-02-vs-cad-03','cadete','group','A','cad-02','cad-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:00:00+01:00','canto-0','Can Cantó · F11'),
('cad-02-vs-cad-04','cadete','group','A','cad-02','cad-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:20:00+01:00','canto-0','Can Cantó · F11'),
('cad-02-vs-cad-05','cadete','group','A','cad-02','cad-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:30:00+01:00','canto-0','Can Cantó · F11'),
('cad-03-vs-cad-04','cadete','group','A','cad-03','cad-04',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:00:00+01:00','kiko','Kiko Serra · F11'),
('cad-03-vs-cad-05','cadete','group','A','cad-03','cad-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:55:00+01:00','canto-0','Can Cantó · F11'),
('cad-04-vs-cad-05','cadete','group','A','cad-04','cad-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:10:00+01:00','canto-0','Can Cantó · F11'),
('cad-06-vs-cad-07','cadete','group','B','cad-06','cad-07',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:31:00+01:00','antoni','Sant Antoni · F11'),
('cad-06-vs-cad-08','cadete','group','B','cad-06','cad-08',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:16:00+01:00','antoni','Sant Antoni · F11'),
('cad-06-vs-cad-09','cadete','group','B','cad-06','cad-09',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:00:00+01:00','josep-0','Sant Josep · F11'),
('cad-07-vs-cad-08','cadete','group','B','cad-07','cad-08',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:02:00+01:00','antoni','Sant Antoni · F11'),
('cad-07-vs-cad-09','cadete','group','B','cad-07','cad-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:15:00+01:00','canto-0','Can Cantó · F11'),
('cad-08-vs-cad-09','cadete','group','B','cad-08','cad-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:25:00+01:00','canto-0','Can Cantó · F11'),
('cad-c1','cadete','consolation',NULL,NULL,NULL,'3A','3B',NULL,NULL,NULL,'2026-12-29T11:02:00+01:00','antoni','Sant Antoni · F11'),
('cad-c2','cadete','consolation',NULL,NULL,NULL,'4A','4B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','kiko','Kiko Serra · F11'),
('cad-c3','cadete','consolation',NULL,NULL,NULL,'5A','3B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','antoni','Sant Antoni · F11'),
('cad-c4','cadete','consolation',NULL,NULL,NULL,'5A','4B',NULL,NULL,NULL,'2026-12-29T10:55:00+01:00','josep-0','Sant Josep · F11'),
('cadete-final','cadete','final',NULL,NULL,NULL,'W:cadete-sf1','W:cadete-sf2',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','putxet-0','Es Putxet · F11'),
('cadete-sf1','cadete','semifinal',NULL,NULL,NULL,'1A','2B',NULL,NULL,NULL,'2026-12-29T10:55:00+01:00','putxet-0','Es Putxet · F11'),
('cadete-sf2','cadete','semifinal',NULL,NULL,NULL,'2A','1B',NULL,NULL,NULL,'2026-12-29T11:00:00+01:00','kiko','Kiko Serra · F11'),
('cadete-third','cadete','third_place',NULL,NULL,NULL,'L:cadete-sf1','L:cadete-sf2',NULL,NULL,NULL,'2026-12-29T16:35:00+01:00','putxet-0','Es Putxet · F11'),
('inf-01-vs-inf-02','infantil','group','A','inf-01','inf-02',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','kiko','Kiko Serra · F11'),
('inf-01-vs-inf-03','infantil','group','A','inf-01','inf-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T11:45:00+01:00','putxet-0','Es Putxet · F11'),
('inf-01-vs-inf-04','infantil','group','A','inf-01','inf-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:55:00+01:00','putxet-0','Es Putxet · F11'),
('inf-01-vs-inf-05','infantil','group','A','inf-01','inf-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:30:00+01:00','putxet-0','Es Putxet · F11'),
('inf-02-vs-inf-03','infantil','group','A','inf-02','inf-03',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:15:00+01:00','kiko','Kiko Serra · F11'),
('inf-02-vs-inf-04','infantil','group','A','inf-02','inf-04',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:55:00+01:00','rafel-0','Sant Rafel · F11'),
('inf-02-vs-inf-05','infantil','group','A','inf-02','inf-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:25:00+01:00','putxet-0','Es Putxet · F11'),
('inf-03-vs-inf-04','infantil','group','A','inf-03','inf-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:20:00+01:00','putxet-0','Es Putxet · F11'),
('inf-03-vs-inf-05','infantil','group','A','inf-03','inf-05',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','kiko','Kiko Serra · F11'),
('inf-04-vs-inf-05','infantil','group','A','inf-04','inf-05',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:10:00+01:00','kiko','Kiko Serra · F11'),
('inf-06-vs-inf-07','infantil','group','B','inf-06','inf-07',NULL,NULL,NULL,NULL,NULL,'2026-12-27T15:20:00+01:00','josep-0','Sant Josep · F11'),
('inf-06-vs-inf-08','infantil','group','B','inf-06','inf-08',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:02:00+01:00','antoni','Sant Antoni · F11'),
('inf-06-vs-inf-09','infantil','group','B','inf-06','inf-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:10:00+01:00','kiko','Kiko Serra · F11'),
('inf-06-vs-inf-10','infantil','group','B','inf-06','inf-10',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:00:00+01:00','kiko','Kiko Serra · F11'),
('inf-06-vs-inf-11','infantil','group','B','inf-06','inf-11',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:25:00+01:00','kiko','Kiko Serra · F11'),
('inf-07-vs-inf-08','infantil','group','B','inf-07','inf-08',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:00:00+01:00','kiko','Kiko Serra · F11'),
('inf-07-vs-inf-09','infantil','group','B','inf-07','inf-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:20:00+01:00','kiko','Kiko Serra · F11'),
('inf-07-vs-inf-10','infantil','group','B','inf-07','inf-10',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:50:00+01:00','rafel-0','Sant Rafel · F11'),
('inf-07-vs-inf-11','infantil','group','B','inf-07','inf-11',NULL,NULL,NULL,NULL,NULL,'2026-12-28T11:00:00+01:00','kiko','Kiko Serra · F11'),
('inf-08-vs-inf-09','infantil','group','B','inf-08','inf-09',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:15:00+01:00','josep-0','Sant Josep · F11'),
('inf-08-vs-inf-10','infantil','group','B','inf-08','inf-10',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:00:00+01:00','kiko','Kiko Serra · F11'),
('inf-08-vs-inf-11','infantil','group','B','inf-08','inf-11',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:15:00+01:00','kiko','Kiko Serra · F11'),
('inf-09-vs-inf-10','infantil','group','B','inf-09','inf-10',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:30:00+01:00','kiko','Kiko Serra · F11'),
('inf-09-vs-inf-11','infantil','group','B','inf-09','inf-11',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:00:00+01:00','rafel-0','Sant Rafel · F11'),
('inf-10-vs-inf-11','infantil','group','B','inf-10','inf-11',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:10:00+01:00','josep-0','Sant Josep · F11'),
('inf-c1','infantil','consolation',NULL,NULL,NULL,'3A','3B',NULL,NULL,NULL,'2026-12-29T12:35:00+01:00','antoni','Sant Antoni · F11'),
('inf-c2','infantil','consolation',NULL,NULL,NULL,'4A','5A',NULL,NULL,NULL,'2026-12-29T16:26:00+01:00','rafel-0','Sant Rafel · F11'),
('infantil-final','infantil','final',NULL,NULL,NULL,'W:infantil-sf1','W:infantil-sf2',NULL,NULL,NULL,'2026-12-29T17:16:00+01:00','antoni','Sant Antoni · F11'),
('infantil-sf1','infantil','semifinal',NULL,NULL,NULL,'1A','2B',NULL,NULL,NULL,'2026-12-29T12:35:00+01:00','rafel-0','Sant Rafel · F11'),
('infantil-sf2','infantil','semifinal',NULL,NULL,NULL,'2A','1B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','rafel-0','Sant Rafel · F11'),
('infantil-third','infantil','third_place',NULL,NULL,NULL,'L:infantil-sf1','L:infantil-sf2',NULL,NULL,NULL,'2026-12-29T17:22:00+01:00','rafel-0','Sant Rafel · F11'),
('u10-01-vs-u10-02','u10','group','A','u10-01','u10-02',NULL,NULL,NULL,NULL,NULL,'2026-12-28T11:30:00+01:00','rafel1','Sant Rafel · 1'),
('u10-01-vs-u10-03','u10','group','A','u10-01','u10-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:25:00+01:00','rafel2','Sant Rafel · 2'),
('u10-01-vs-u10-04','u10','group','A','u10-01','u10-04',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:58:00+01:00','canto-2','Can Cantó · 2'),
('u10-02-vs-u10-01','u10','group','A','u10-02','u10-01',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:55:00+01:00','rafel2','Sant Rafel · 2'),
('u10-02-vs-u10-03','u10','group','A','u10-02','u10-03',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:20:00+01:00','canto-2','Can Cantó · 2'),
('u10-02-vs-u10-04','u10','group','A','u10-02','u10-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:20:00+01:00','rafel2','Sant Rafel · 2'),
('u10-03-vs-u10-01','u10','group','A','u10-03','u10-01',NULL,NULL,NULL,NULL,NULL,'2026-12-29T12:45:00+01:00','canto-1','Can Cantó · 1'),
('u10-03-vs-u10-02','u10','group','A','u10-03','u10-02',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','putxet2','Es Putxet · 2'),
('u10-03-vs-u10-04','u10','group','A','u10-03','u10-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:01:00+01:00','rafel1','Sant Rafel · 1'),
('u10-04-vs-u10-01','u10','group','A','u10-04','u10-01',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:10:00+01:00','canto-1','Can Cantó · 1'),
('u10-04-vs-u10-02','u10','group','A','u10-04','u10-02',NULL,NULL,NULL,NULL,NULL,'2026-12-29T11:50:00+01:00','canto-1','Can Cantó · 1'),
('u10-04-vs-u10-03','u10','group','A','u10-04','u10-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:55:00+01:00','rafel1','Sant Rafel · 1'),
('u10-final','u10','final',NULL,NULL,NULL,'1A','2A',NULL,NULL,NULL,'2026-12-29T16:27:00+01:00','josep2','Sant Josep · 2'),
('u10-third','u10','third_place',NULL,NULL,NULL,'3A','4A',NULL,NULL,NULL,'2026-12-29T16:27:00+01:00','canto-1','Can Cantó · 1'),
('u11-01-vs-u11-02','u11','group','A','u11-01','u11-02',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:15:00+01:00','rafel2','Sant Rafel · 2'),
('u11-01-vs-u11-03','u11','group','A','u11-01','u11-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:25:00+01:00','josep1','Sant Josep · 1'),
('u11-01-vs-u11-04','u11','group','A','u11-01','u11-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:50:00+01:00','josep2','Sant Josep · 2'),
('u11-01-vs-u11-05','u11','group','A','u11-01','u11-05',NULL,NULL,NULL,NULL,NULL,'2026-12-27T15:40:00+01:00','rafel1','Sant Rafel · 1'),
('u11-01-vs-u11-06','u11','group','A','u11-01','u11-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:15:00+01:00','josep2','Sant Josep · 2'),
('u11-02-vs-u11-03','u11','group','A','u11-02','u11-03',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:05:00+01:00','canto-1','Can Cantó · 1'),
('u11-02-vs-u11-04','u11','group','A','u11-02','u11-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:15:00+01:00','josep1','Sant Josep · 1'),
('u11-02-vs-u11-05','u11','group','A','u11-02','u11-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T11:10:00+01:00','josep2','Sant Josep · 2'),
('u11-02-vs-u11-06','u11','group','A','u11-02','u11-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:45:00+01:00','josep1','Sant Josep · 1'),
('u11-03-vs-u11-04','u11','group','A','u11-03','u11-04',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','rafel2','Sant Rafel · 2'),
('u11-03-vs-u11-05','u11','group','A','u11-03','u11-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:35:00+01:00','josep1','Sant Josep · 1'),
('u11-03-vs-u11-06','u11','group','A','u11-03','u11-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:15:00+01:00','josep2','Sant Josep · 2'),
('u11-04-vs-u11-05','u11','group','A','u11-04','u11-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:45:00+01:00','josep2','Sant Josep · 2'),
('u11-04-vs-u11-06','u11','group','A','u11-04','u11-06',NULL,NULL,NULL,NULL,NULL,'2026-12-29T09:00:00+01:00','canto-2','Can Cantó · 2'),
('u11-05-vs-u11-06','u11','group','A','u11-05','u11-06',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:15:00+01:00','rafel1','Sant Rafel · 1'),
('u11-07-vs-u11-08','u11','group','B','u11-07','u11-08',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','canto-2','Can Cantó · 2'),
('u11-07-vs-u11-09','u11','group','B','u11-07','u11-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:00:00+01:00','josep1','Sant Josep · 1'),
('u11-07-vs-u11-10','u11','group','B','u11-07','u11-10',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:55:00+01:00','canto-1','Can Cantó · 1'),
('u11-07-vs-u11-11','u11','group','B','u11-07','u11-11',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:15:00+01:00','canto-2','Can Cantó · 2'),
('u11-07-vs-u11-12','u11','group','B','u11-07','u11-12',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:45:00+01:00','josep2','Sant Josep · 2'),
('u11-08-vs-u11-09','u11','group','B','u11-08','u11-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:20:00+01:00','josep1','Sant Josep · 1'),
('u11-08-vs-u11-10','u11','group','B','u11-08','u11-10',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:05:00+01:00','josep1','Sant Josep · 1'),
('u11-08-vs-u11-11','u11','group','B','u11-08','u11-11',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:30:00+01:00','josep1','Sant Josep · 1'),
('u11-08-vs-u11-12','u11','group','B','u11-08','u11-12',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:53:00+01:00','canto-2','Can Cantó · 2'),
('u11-09-vs-u11-10','u11','group','B','u11-09','u11-10',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:05:00+01:00','canto-1','Can Cantó · 1'),
('u11-09-vs-u11-11','u11','group','B','u11-09','u11-11',NULL,NULL,NULL,NULL,NULL,'2026-12-28T11:50:00+01:00','josep1','Sant Josep · 1'),
('u11-09-vs-u11-12','u11','group','B','u11-09','u11-12',NULL,NULL,NULL,NULL,NULL,'2026-12-27T15:25:00+01:00','canto-2','Can Cantó · 2'),
('u11-10-vs-u11-11','u11','group','B','u11-10','u11-11',NULL,NULL,NULL,NULL,NULL,'2026-12-27T15:15:00+01:00','canto-1','Can Cantó · 1'),
('u11-10-vs-u11-12','u11','group','B','u11-10','u11-12',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:55:00+01:00','josep1','Sant Josep · 1'),
('u11-11-vs-u11-12','u11','group','B','u11-11','u11-12',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:20:00+01:00','josep2','Sant Josep · 2'),
('u11-final','u11','final',NULL,NULL,NULL,'W:u11-sf1','W:u11-sf2',NULL,NULL,NULL,'2026-12-29T17:36:00+01:00','putxet2','Es Putxet · 2'),
('u11-sf1','u11','semifinal',NULL,NULL,NULL,'1A','2B',NULL,NULL,NULL,'2026-12-29T12:43:00+01:00','putxet2','Es Putxet · 2'),
('u11-sf2','u11','semifinal',NULL,NULL,NULL,'2A','1B',NULL,NULL,NULL,'2026-12-29T12:43:00+01:00','canto-2','Can Cantó · 2'),
('u11-third','u11','third_place',NULL,NULL,NULL,'L:u11-sf1','L:u11-sf2',NULL,NULL,NULL,'2026-12-29T17:36:00+01:00','putxet1','Es Putxet · 1'),
('u12-01-vs-u12-02','u12','group','A','u12-01','u12-02',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:50:00+01:00','putxet2','Es Putxet · 2'),
('u12-01-vs-u12-03','u12','group','A','u12-01','u12-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:00:00+01:00','putxet1','Es Putxet · 1'),
('u12-01-vs-u12-04','u12','group','A','u12-01','u12-04',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','canto-1','Can Cantó · 1'),
('u12-02-vs-u12-03','u12','group','A','u12-02','u12-03',NULL,NULL,NULL,NULL,NULL,'2026-12-29T11:45:00+01:00','rafel1','Sant Rafel · 1'),
('u12-02-vs-u12-04','u12','group','A','u12-02','u12-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:00:00+01:00','putxet2','Es Putxet · 2'),
('u12-03-vs-u12-04','u12','group','A','u12-03','u12-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:45:00+01:00','putxet2','Es Putxet · 2'),
('u12-05-vs-u12-06','u12','group','B','u12-05','u12-06',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','josep1','Sant Josep · 1'),
('u12-05-vs-u12-07','u12','group','B','u12-05','u12-07',NULL,NULL,NULL,NULL,NULL,'2026-12-29T11:48:00+01:00','canto-2','Can Cantó · 2'),
('u12-05-vs-u12-08','u12','group','B','u12-05','u12-08',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:15:00+01:00','putxet2','Es Putxet · 2'),
('u12-05-vs-u12-09','u12','group','B','u12-05','u12-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:30:00+01:00','putxet1','Es Putxet · 1'),
('u12-06-vs-u12-07','u12','group','B','u12-06','u12-07',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:45:00+01:00','putxet1','Es Putxet · 1'),
('u12-06-vs-u12-08','u12','group','B','u12-06','u12-08',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:30:00+01:00','putxet2','Es Putxet · 2'),
('u12-06-vs-u12-09','u12','group','B','u12-06','u12-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:15:00+01:00','putxet1','Es Putxet · 1'),
('u12-07-vs-u12-08','u12','group','B','u12-07','u12-08',NULL,NULL,NULL,NULL,NULL,'2026-12-27T14:30:00+01:00','josep2','Sant Josep · 2'),
('u12-07-vs-u12-09','u12','group','B','u12-07','u12-09',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:55:00+01:00','putxet1','Es Putxet · 1'),
('u12-08-vs-u12-09','u12','group','B','u12-08','u12-09',NULL,NULL,NULL,NULL,NULL,'2026-12-29T11:45:00+01:00','rafel2','Sant Rafel · 2'),
('u12-c1','u12','consolation',NULL,NULL,NULL,'3A','3B',NULL,NULL,NULL,'2026-12-29T17:24:00+01:00','canto-2','Can Cantó · 2'),
('u12-c2','u12','consolation',NULL,NULL,NULL,'4A','4B',NULL,NULL,NULL,'2026-12-29T15:38:00+01:00','josep1','Sant Josep · 1'),
('u12-c3','u12','consolation',NULL,NULL,NULL,'3A','5B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','josep2','Sant Josep · 2'),
('u12-c4','u12','consolation',NULL,NULL,NULL,'4A','5B',NULL,NULL,NULL,'2026-12-29T17:28:00+01:00','josep2','Sant Josep · 2'),
('u12-final','u12','final',NULL,NULL,NULL,'W:u12-sf1','W:u12-sf2',NULL,NULL,NULL,'2026-12-29T17:36:00+01:00','josep1','Sant Josep · 1'),
('u12-sf1','u12','semifinal',NULL,NULL,NULL,'1A','2B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','canto-1','Can Cantó · 1'),
('u12-sf2','u12','semifinal',NULL,NULL,NULL,'2A','1B',NULL,NULL,NULL,'2026-12-29T15:30:00+01:00','canto-2','Can Cantó · 2'),
('u12-third','u12','third_place',NULL,NULL,NULL,'L:u12-sf1','L:u12-sf2',NULL,NULL,NULL,'2026-12-29T17:24:00+01:00','canto-1','Can Cantó · 1'),
('u9-01-vs-u9-02','u9','group','A','u9-01','u9-02',NULL,NULL,NULL,'putxet1','Es Putxet 1','2026-12-27T15:30:00+01:00','putxet2','Es Putxet · 2'),
('u9-01-vs-u9-03','u9','group','A','u9-01','u9-03',NULL,NULL,NULL,NULL,NULL,'2026-12-27T17:05:00+01:00','putxet2','Es Putxet · 2'),
('u9-01-vs-u9-04','u9','group','A','u9-01','u9-04',NULL,NULL,NULL,NULL,NULL,'2026-12-28T19:15:00+01:00','rafel2','Sant Rafel · 2'),
('u9-01-vs-u9-05','u9','group','A','u9-01','u9-05',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','putxet1','Es Putxet · 1'),
('u9-01-vs-u9-06','u9','group','A','u9-01','u9-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T17:40:00+01:00','rafel1','Sant Rafel · 1'),
('u9-02-vs-u9-03','u9','group','A','u9-02','u9-03',NULL,NULL,NULL,NULL,NULL,'2026-12-28T18:15:00+01:00','rafel2','Sant Rafel · 2'),
('u9-02-vs-u9-04','u9','group','A','u9-02','u9-04',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','josep2','Sant Josep · 2'),
('u9-02-vs-u9-05','u9','group','A','u9-02','u9-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T12:25:00+01:00','rafel1','Sant Rafel · 1'),
('u9-02-vs-u9-06','u9','group','A','u9-02','u9-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T16:05:00+01:00','rafel1','Sant Rafel · 1'),
('u9-03-vs-u9-04','u9','group','A','u9-03','u9-04',NULL,NULL,NULL,NULL,NULL,'2026-12-27T15:30:00+01:00','putxet1','Es Putxet · 1'),
('u9-03-vs-u9-05','u9','group','A','u9-03','u9-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T15:30:00+01:00','rafel2','Sant Rafel · 2'),
('u9-03-vs-u9-06','u9','group','A','u9-03','u9-06',NULL,NULL,NULL,NULL,NULL,'2026-12-29T10:00:00+01:00','josep1','Sant Josep · 1'),
('u9-04-vs-u9-05','u9','group','A','u9-04','u9-05',NULL,NULL,NULL,NULL,NULL,'2026-12-28T10:35:00+01:00','rafel1','Sant Rafel · 1'),
('u9-04-vs-u9-06','u9','group','A','u9-04','u9-06',NULL,NULL,NULL,NULL,NULL,'2026-12-28T09:00:00+01:00','rafel2','Sant Rafel · 2'),
('u9-05-vs-u9-06','u9','group','A','u9-05','u9-06',NULL,NULL,NULL,NULL,NULL,'2026-12-27T16:56:00+01:00','putxet1','Es Putxet · 1'),
('u9-final','u9','final',NULL,NULL,NULL,'W:u9-sf1','W:u9-sf2',NULL,NULL,NULL,'2026-12-29T16:35:00+01:00','josep1','Sant Josep · 1'),
('u9-sf1','u9','semifinal',NULL,NULL,NULL,'1A','4A',NULL,NULL,NULL,'2026-12-29T11:56:00+01:00','josep1','Sant Josep · 1'),
('u9-sf2','u9','semifinal',NULL,NULL,NULL,'2A','3A',NULL,NULL,NULL,'2026-12-29T11:56:00+01:00','josep2','Sant Josep · 2'),
('u9-third','u9','third_place',NULL,NULL,NULL,'L:u9-sf1','L:u9-sf2',NULL,NULL,NULL,'2026-12-29T16:27:00+01:00','canto-2','Can Cantó · 2');
insert into expected_teams (id,name,category_id,group_name) values
('cad-01','Blackburn Rovers FC','cadete','A'),
('cad-02','CD Génova','cadete','A'),
('cad-03','Sherdor FC Academy','cadete','A'),
('cad-04','UD Ibiza','cadete','A'),
('cad-05','SD Portmany A','cadete','A'),
('cad-06','Lokomotiv FC Academy','cadete','B'),
('cad-07','CD Madre Alberta','cadete','B'),
('cad-08','SD Ibiza','cadete','B'),
('cad-09','SD Portmany B','cadete','B'),
('inf-01','Sporting de Braga','infantil','A'),
('inf-02','CD San Cayetano','infantil','A'),
('inf-03','Sherdor FC Academy U13','infantil','A'),
('inf-04','UD Ibiza','infantil','A'),
('inf-05','SD Portmany A','infantil','A'),
('inf-06','UD Collerense','infantil','B'),
('inf-07','CE Constància','infantil','B'),
('inf-08','Sherdor FC Academy U14','infantil','B'),
('inf-09','SD Portmany Atlético','infantil','B'),
('inf-10','UE Sant Josep','infantil','B'),
('inf-11','SD Portmany B','infantil','B'),
('u10-01','Vitoria de Guimaraes','u10','A'),
('u10-02','SCR Peña Deportiva A','u10','A'),
('u10-03','SCR Peña Deportiva B','u10','A'),
('u10-04','SD Portmany','u10','A'),
('u11-01','FC Barcelona','u11','A'),
('u11-02','CD Génova','u11','A'),
('u11-03','CE Cide','u11','A'),
('u11-04','CF Sant Rafel','u11','A'),
('u11-05','UD Ibiza','u11','A'),
('u11-06','CD Puig d''en Valls B','u11','A'),
('u11-07','At. Baleares','u11','B'),
('u11-08','Ultimate Madrid','u11','B'),
('u11-09','CD Puig d''en Valls','u11','B'),
('u11-10','SD Ibiza','u11','B'),
('u11-11','SCR Peña Deportiva','u11','B'),
('u11-12','SD Portmany','u11','B'),
('u12-01','Elche CF','u12','A'),
('u12-02','Club Calcio Oldenburg','u12','A'),
('u12-03','UD Ibiza','u12','A'),
('u12-04','SD Portmany','u12','A'),
('u12-05','CD Guayarmina','u12','B'),
('u12-06','Sherdor FC Academy','u12','B'),
('u12-07','SD Ibiza','u12','B'),
('u12-08','PE Sant Jordi','u12','B'),
('u12-09','CF Sant Rafel','u12','B'),
('u9-01','AD Col. San Pedro','u9','A'),
('u9-02','UD Ibiza','u9','A'),
('u9-03','SD Portmany','u9','A'),
('u9-04','PE Sant Jordi','u9','A'),
('u9-05','Club Calcio Oldenburg','u9','A'),
('u9-06','A.D. Penya Independent','u9','A');
insert into public.venues (id,name,address,maps_url) values
('canto','Can Cantó','Carrer des Cubells 12, Eivissa','https://www.google.com/maps/search/?api=1&query=Can+Cant%C3%B3+Eivissa');
insert into public.pitches (id,venue_id,name,active,formats) values
('putxet-0','putxet','Es Putxet · F11',true,array[11]),
('josep-0','josep','Sant Josep · F11',true,array[11]),
('rafel-0','rafel','Sant Rafel · F11',true,array[11]),
('canto-0','canto','Can Cantó · F11',true,array[11]),
('canto-1','canto','Can Cantó · 1',true,array[7,8]),
('canto-2','canto','Can Cantó · 2',true,array[7,8]);


do $guard$
begin
    if (select count(*) from public.matches)<>146
       or (select count(*) from trofeu_release.candidate)<>146
       or (select count(*) from public.teams)<>51
       or (select count(*) from public.categories)<>6
       or (select count(*) from public.venues)<>6
       or (select count(*) from public.pitches)<>14 then
        raise exception 'El inventario ha cambiado. Revisa antes de publicar.';
    end if;
    if exists (
        select 1 from expected_teams e full join public.teams t using (id)
        where e.id is null or t.id is null or (e.name,e.category_id,e.group_name)
           is distinct from (t.name,t.category_id,t.group_name)
    ) then
        raise exception 'Cambió la identidad de los equipos.';
    end if;
    if exists (select 1 from public.match_events)
       or exists (select 1 from public.group_qualifications)
       or exists (select 1 from public.matches where status<>'scheduled' or scoring_mode<>'manual'
          or (num_nonnulls(home_score,away_score,home_penalties,away_penalties)>0 or home_fair_play<>0 or away_fair_play<>0)) then
        raise exception 'Existe actividad deportiva. Publicación detenida.';
    end if;
    if exists (
        select 1 from trofeu_release.candidate c left join public.matches m using(id)
        where m.id is null or (m.category_id,m.phase,m.group_name,m.home_team_id,m.away_team_id,
              m.home_source,m.away_source,m.kickoff_at,m.pitch_id,m.venue)
          is distinct from (c.category_id,c.phase,c.group_name,c.home_team_id,c.away_team_id,
                            c.home_source,c.away_source,c.prior_kickoff,c.prior_pitch,c.prior_venue)
    ) then
        raise exception 'Identidad, cruces u horarios previos distintos del inventario autorizado.';
    end if;
end
$guard$;
create table trofeu_release.before_calendar as
select id,kickoff_at,pitch_id,venue,updated_at from public.matches;
alter table trofeu_release.before_calendar add primary key(id);
alter table trofeu_release.before_calendar enable row level security;
revoke all on trofeu_release.before_calendar from public, anon, authenticated;
update public.matches m
set kickoff_at=c.kickoff_at,pitch_id=c.pitch_id,venue=c.venue,updated_at=now()
from trofeu_release.candidate c
where m.id=c.id;
do $guard$
begin
    if (select count(*) from public.matches m join trofeu_release.candidate c using(id)
        where (m.kickoff_at,m.pitch_id,m.venue)=(c.kickoff_at,c.pitch_id,c.venue))<>146 then
        raise exception 'Verificación de publicación fallida.';
    end if;
end
$guard$;
commit;
