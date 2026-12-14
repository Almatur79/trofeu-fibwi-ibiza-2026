"""Generate the private calendar replacement SQL from the approved fixture manifest."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'docs/certificacion/calendario-oficial/integracion.json'
source = json.loads(SOURCE.read_text())
aliases = {'u9-pi':'u9-06','u9-sp':'u9-01','u10-vi':'u10-01'}
teams = [{**{k:t[k] for k in ('name','category_id','group_name')},
          'id':t['id_existente_nombre_exacto'] or aliases.get(t['id'],t['id'])} for t in source['equipos']]
mapping = {t['id']: row['id'] for t,row in zip(source['equipos'],teams)}
keys = ('id','category_id','phase','group_name','kickoff_at','venue','pitch_id',
        'home_team_id','away_team_id','home_source','away_source')
matches = [{k:(mapping.get(m[k]) if k in ('home_team_id','away_team_id') else m[k]) for k in keys}
           for m in source['partidos']]
assert len(teams)==len(set(mapping.values()))==51
assert len(matches)==len({m['id'] for m in matches})==140
assert len({m['pitch_id'] for m in matches})==9


def literal(data):
    return "'" + json.dumps(data,ensure_ascii=False,separators=(',',':')).replace("'","''") + "'::jsonb"


print(f'-- SHA256 fuente inmutable: {hashlib.sha256(SOURCE.read_bytes()).hexdigest()}')
print('BEGIN;')
print("""
SET LOCAL lock_timeout='8s';
SELECT pg_advisory_xact_lock(861629140);
LOCK TABLE public.matches, public.teams, public.pitches, public.match_events, public.players,
 public.coaches, public.roster_import_audit, public.team_kits, public.group_qualifications,
 trofeu_private.workspace, trofeu_private.scores, trofeu_private.official IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
 IF (SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY m.id)) FROM public.matches m)
    IS DISTINCT FROM '35e984efac166a7d4a9c1e21395ac7ae' THEN
   RAISE EXCEPTION 'Inventario activo no coincide con el respaldo verificado';
 END IF;
 IF EXISTS(SELECT 1 FROM public.matches WHERE status<>'scheduled' OR home_score IS NOT NULL OR away_score IS NOT NULL)
   OR EXISTS(SELECT 1 FROM public.match_events) OR EXISTS(SELECT 1 FROM public.players)
   OR EXISTS(SELECT 1 FROM public.coaches) OR EXISTS(SELECT 1 FROM public.roster_import_audit)
   OR EXISTS(SELECT 1 FROM public.group_qualifications) OR EXISTS(SELECT 1 FROM trofeu_private.scores)
   OR EXISTS(SELECT 1 FROM trofeu_private.official) OR EXISTS(SELECT 1 FROM trofeu_private.players) THEN
   RAISE EXCEPTION 'Hay actividad deportiva o plantillas que requieren conciliación';
 END IF;
END
$guard$;
CREATE SCHEMA trofeu_reversion_140;
REVOKE ALL ON SCHEMA trofeu_reversion_140 FROM PUBLIC, anon, authenticated, trofeu_worker;
CREATE TABLE trofeu_reversion_140.matches AS TABLE public.matches;
CREATE TABLE trofeu_reversion_140.teams AS TABLE public.teams;
CREATE TABLE trofeu_reversion_140.workspace AS TABLE trofeu_private.workspace;
""")
print(f"""CREATE TEMP TABLE incoming_teams ON COMMIT DROP AS SELECT * FROM jsonb_to_recordset({literal(teams)})
 AS t(id text,name text,category_id text,group_name text);
CREATE TEMP TABLE incoming_matches ON COMMIT DROP AS SELECT * FROM jsonb_to_recordset({literal(matches)})
 AS t(id text,category_id text,phase text,group_name text,kickoff_at timestamptz,venue text,pitch_id text,
      home_team_id text,away_team_id text,home_source text,away_source text);""")
print("""
DO $guard$
BEGIN
 IF EXISTS (SELECT 1 FROM public.team_kits k WHERE NOT EXISTS(SELECT 1 FROM incoming_teams t WHERE t.id=k.team_id)) THEN
   RAISE EXCEPTION 'Equipaciones asociadas a equipos históricos sin correspondencia';
 END IF;
 IF EXISTS (SELECT 1 FROM incoming_matches m LEFT JOIN public.pitches p ON p.id=m.pitch_id
            WHERE p.id IS NULL OR NOT p.active) THEN
   RAISE EXCEPTION 'Catálogo de campos incompleto';
 END IF;
END
$guard$;
DELETE FROM public.matches;
INSERT INTO public.teams(id,category_id,name,group_name)
SELECT id,category_id,name,group_name FROM incoming_teams
ON CONFLICT(id) DO UPDATE SET name=excluded.name,group_name=excluded.group_name;
DELETE FROM public.teams t WHERE NOT EXISTS(SELECT 1 FROM incoming_teams i WHERE i.id=t.id);
INSERT INTO public.matches(id,category_id,phase,group_name,kickoff_at,venue,pitch_id,
 home_team_id,away_team_id,home_source,away_source)
SELECT id,category_id,phase,group_name,kickoff_at,venue,pitch_id,
 home_team_id,away_team_id,home_source,away_source FROM incoming_matches;
UPDATE trofeu_private.workspace SET published='{}', revision=revision+1 WHERE id=1;
DO $guard$
BEGIN
 IF (SELECT count(*) FROM public.matches)<>140 OR (SELECT count(*) FROM public.teams)<>51
   OR (SELECT count(DISTINCT pitch_id) FROM public.matches)<>9
   OR EXISTS(SELECT id,category_id,phase,group_name,kickoff_at,venue,pitch_id,
              home_team_id,away_team_id,home_source,away_source FROM public.matches
             EXCEPT SELECT * FROM incoming_matches) THEN
   RAISE EXCEPTION 'La carga no reproduce íntegramente el inventario aprobado';
 END IF;
END
$guard$;
COMMIT;
""")
