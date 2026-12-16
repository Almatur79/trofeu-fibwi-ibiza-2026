"""Generate the guarded forward and reverse transactions from the reviewed data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = 'xlazediodcplxnkusakb'
BEFORE = 'e82feeab0500e446c9882b6dbf83b9b3'
ARCHIVE = 'trofeu_calendario_145_reversion'
COLUMNS = 'id,category_id,phase,group_name,home_team_id,away_team_id,home_source,away_source,kickoff_at,venue,pitch_id'.split(',')
SET_COLUMNS = ','.join(f'{key}=s.{key}' for key in COLUMNS if key!='id')
NEW_TEAMS = ('u11-penya-independent','u12-penya-independent')


def sql(value):
    return 'NULL' if value is None else "'"+str(value).replace("'","''")+"'"


def rows(items,keys):
    return ',\n'.join('('+','.join(sql(row[key]) for key in keys)+')' for row in items)


def ids(items):
    return '('+','.join(map(sql,items))+')'


def common():
    return f"""BEGIN;
SET LOCAL lock_timeout='10s';
SET LOCAL TIME ZONE 'UTC';
LOCK TABLE public.matches, public.teams, public.match_events, public.group_qualifications,
  trofeu_private.workspace, trofeu_private.scores, trofeu_private.official,
  trofeu_private.corrections IN SHARE ROW EXCLUSIVE MODE;
DO $gate$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM '{PROJECT}' THEN
   RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
 IF EXISTS(SELECT 1 FROM public.matches WHERE status<>'scheduled' OR home_score IS NOT NULL OR away_score IS NOT NULL)
   OR EXISTS(SELECT 1 FROM public.match_events) OR EXISTS(SELECT 1 FROM public.group_qualifications)
   OR EXISTS(SELECT 1 FROM trofeu_private.scores) OR EXISTS(SELECT 1 FROM trofeu_private.official)
   OR EXISTS(SELECT 1 FROM trofeu_private.corrections) THEN
   RAISE EXCEPTION 'Actividad deportiva detectada. Se requiere conciliación';
 END IF;
END
$gate$;
"""


def generate():
    data=json.loads((ROOT/'inventario.json').read_text())
    diff=json.loads((ROOT/'diferencias.json').read_text())['comparacion']
    removed=[d['id'] for d in diff if d['accion']=='Suprimido']
    added=[d['id'] for d in diff if d['accion']=='Nuevo']
    updated=[d['id'] for d in diff if d['accion']=='Modificado']
    matches={m['id']:m for m in data['partidos']}
    new_teams=[t for t in data['equipos'] if t['id'] in NEW_TEAMS]
    fingerprint="SELECT md5(string_agg(to_jsonb(m)::text,'|' ORDER BY id)) FROM public.matches m"
    apply=common()+f"""
DO $verify$
BEGIN
 IF ({fingerprint}) IS DISTINCT FROM '{BEFORE}'
    OR (SELECT count(*) FROM public.teams)<>51 THEN
   RAISE EXCEPTION 'Inventario previo distinto de la referencia auditada';
 END IF;
END
$verify$;
CREATE SCHEMA {ARCHIVE};
REVOKE ALL ON SCHEMA {ARCHIVE} FROM PUBLIC, anon, authenticated, trofeu_worker;
CREATE TABLE {ARCHIVE}.matches_before AS SELECT * FROM public.matches;
CREATE TABLE {ARCHIVE}.checks AS SELECT ''::text AS matches_after;
REVOKE ALL ON ALL TABLES IN SCHEMA {ARCHIVE} FROM PUBLIC, anon, authenticated, trofeu_worker;

INSERT INTO public.teams(id,category_id,group_name,name) VALUES
{rows(new_teams,['id','category_id','group_name','name'])};

CREATE TEMP TABLE calendar_145_stage AS SELECT {','.join(COLUMNS)} FROM public.matches WITH NO DATA;
INSERT INTO calendar_145_stage({','.join(COLUMNS)}) VALUES
{rows([matches[mid] for mid in updated+added],COLUMNS)};
UPDATE public.matches m SET {SET_COLUMNS},updated_at=clock_timestamp()
  FROM calendar_145_stage s WHERE m.id=s.id AND m.id IN {ids(updated)};
DELETE FROM public.matches WHERE id IN {ids(removed)};
INSERT INTO public.matches({','.join(COLUMNS)})
 SELECT {','.join(COLUMNS)} FROM calendar_145_stage WHERE id IN {ids(added)};

DO $verify$
BEGIN
 IF (SELECT count(*) FROM public.matches)<>145 OR (SELECT count(*) FROM public.teams)<>53
   OR (SELECT count(DISTINCT pitch_id) FROM public.matches)<>9
   OR (SELECT count(DISTINCT category_id) FROM public.matches)<>6
   OR EXISTS(SELECT 1 FROM calendar_145_stage s LEFT JOIN public.matches m USING (id)
             WHERE m.id IS NULL OR (to_jsonb(m)-ARRAY['status','updated_at','scoring_mode','home_score','away_score','home_penalties','away_penalties','home_fair_play','away_fair_play']) IS DISTINCT FROM to_jsonb(s)) THEN
   RAISE EXCEPTION 'Falló la verificación posterior de los partidos';
 END IF;
END
$verify$;
UPDATE {ARCHIVE}.checks SET matches_after=({fingerprint});
COMMIT;
"""
    reverse=common()+f"""
DO $verify$
DECLARE relation regclass;
DECLARE occupied boolean;
BEGIN
 FOR relation IN SELECT to_regclass(name) FROM unnest(ARRAY[
   'public.players','public.coaches','public.team_kits','trofeu_private.team_crests','public.roster_import_audit'
 ]) AS r(name) LOOP
   IF relation IS NOT NULL THEN
     EXECUTE format('LOCK TABLE %s IN SHARE ROW EXCLUSIVE MODE',relation);
     EXECUTE format('SELECT EXISTS(SELECT 1 FROM %s WHERE team_id IN (%L,%L))',relation,{sql(NEW_TEAMS[0])},{sql(NEW_TEAMS[1])}) INTO occupied;
     IF occupied THEN RAISE EXCEPTION 'Datos nuevos en %. Se requiere conciliación',relation; END IF;
   END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM public.teams WHERE id IN {ids(NEW_TEAMS)} AND (crest_url IS NOT NULL OR photo_url IS NOT NULL)) THEN
   RAISE EXCEPTION 'Imágenes nuevas. Se requiere conciliación';
 END IF;
 IF ({fingerprint}) IS DISTINCT FROM (SELECT matches_after FROM {ARCHIVE}.checks) THEN
   RAISE EXCEPTION 'El calendario posterior cambió. Se requiere conciliación';
 END IF;
END
$verify$;
DELETE FROM public.matches WHERE id IN {ids(added)};
UPDATE public.matches m SET {SET_COLUMNS},updated_at=s.updated_at
  FROM {ARCHIVE}.matches_before s WHERE m.id=s.id AND m.id IN {ids(updated)};
INSERT INTO public.matches SELECT * FROM {ARCHIVE}.matches_before WHERE id IN {ids(removed)};
DELETE FROM public.teams WHERE id IN {ids(NEW_TEAMS)};
DO $verify$
BEGIN
 IF ({fingerprint}) IS DISTINCT FROM '{BEFORE}' OR (SELECT count(*) FROM public.teams)<>51 THEN
   RAISE EXCEPTION 'La reversión no reprodujo el estado de partida';
 END IF;
END
$verify$;
COMMIT;
"""
    (ROOT/'aplicar-145.sql').write_text(apply)
    (ROOT/'revertir-145.sql').write_text(reverse)


if __name__=='__main__':
    generate()
