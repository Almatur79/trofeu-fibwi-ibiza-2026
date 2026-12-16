"""Rehearse the submitted fixtures with fictional scores on disposable loopback PG."""
import json
from pathlib import Path
import sys

import psycopg
from psycopg.rows import dict_row

from validar import audit, load

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'planificador'))
import alojado
from competicion import matches_with_results, score_update, u11_second
from servidor import PostgresSession

DSN = 'postgresql://postgres@127.0.0.1:55432/trofeu_cert_calendario_oficial_local'


def exercise(db,target,teams,groups,fixtures,expected):
    # The source provides neither internal IDs nor a twin Kiko pitch in the existing schema.
    for pitch in ('kiko1','kiko2'):
        db.execute("""insert into public.pitches(id,venue_id,name,formats)
                      values (%s,'kiko',%s,'{7,8}')""",(pitch,'Kiko Serra '+pitch[-1]))
    db.execute('delete from public.matches')
    db.execute('delete from public.teams')
    for team in teams.values():
        db.execute("""insert into public.teams(id,category_id,group_name,name)
                      values (%(id)s,%(category_id)s,%(group_name)s,%(name)s)""",team)
    for row,*_ in fixtures.values():
        db.execute("""insert into public.matches(id,category_id,phase,group_name,home_team_id,away_team_id,
                      home_source,away_source,kickoff_at,venue,pitch_id)
                      values (%(id)s,%(category_id)s,%(phase)s,%(group_name)s,%(home_team_id)s,%(away_team_id)s,
                      %(home_source)s,%(away_source)s,%(kickoff_at)s,%(venue)s,%(pitch_id)s)""",row)
    session = PostgresSession(db)
    starters = alojado.match_inventory(session)
    assert len(starters)==len(fixtures)
    catalogue=alojado.pitch_catalog(session)
    operational=alojado.operational_pitches(session,starters)
    assert len(catalogue)>len(operational)==9
    assert {field['id'] for field in operational}=={
        'canto-0','putxet-1','putxet-2','kiko-1','kiko-2','antoni-0','josep-0','rafel-1','rafel-2'}
    results = {}
    regular = sorted(fixtures,key=lambda mid:fixtures[mid][2:4])
    for mid in regular:
        fixture = starters[mid]
        if fixture['phase']!='group':
            continue
        category,group = fixture['category_id'],fixture['group_name']
        participants = groups[category,group]
        x,y = (participants.index(fixture[side+'_team_id']) for side in ('home','away'))
        margin = 4 if category=='u11' and group==target else 1
        score = (margin,0) if x<y else (0,margin)
        if category=='u11' and len(participants)==5 and group!=target and {x,y}=={1,4}:
            score = (1,1)
        results[mid] = score_update(fixture,dict(status='finished',home_score=score[0],away_score=score[1]))
        alojado.store_results(session,{mid:{**fixture,**results[mid]}},mid)

    rows,tables = matches_with_results(None,results,{},starters)
    alojado.store_bracket(session,rows)
    decision = u11_second(tables)
    assert decision['group']==target,decision
    for cat,group in groups:
        assert tables[cat,group]['complete'] and not any(r['unresolved'] for r in tables[cat,group]['rows'])
        assert [r['team'] for r in tables[cat,group]['rows']]==groups[cat,group]
    by_row = {data[1]:mid for mid,data in fixtures.items()}
    for match in expected:
        mid = by_row[match['fila']]
        for side in ('local','visitante'):
            rank,group = match[side]
            want = tables['u11',group]['rows'][int(rank)-1]['team']
            assert rows[mid][('home' if side=='local' else 'away')+'_team_id']==want,(mid,side,want)

    for mid in regular:
        if mid in results:
            continue
        current = rows[mid]
        body = dict(status='finished',home_score=1,away_score=1,home_penalties=6,away_penalties=5)
        results[mid] = score_update(current,body)
        rows,tables = matches_with_results(None,results,{},starters)
        alojado.store_results(session,rows,mid)
    persisted = alojado.match_inventory(session)
    assert len(persisted)==len(fixtures)
    for mid,row in persisted.items():
        assert row['status']=='finished'
        assert (row['home_team_id'],row['away_team_id'])==(rows[mid]['home_team_id'],rows[mid]['away_team_id'])
        assert row['kickoff_at']==starters[mid]['kickoff_at'] and row['pitch_id']==starters[mid]['pitch_id']
    return dict(rama=target,partidos_finalizados=len(persisted),equipos=len(teams),campos_operativos=len(operational),
                cruces_sub11=len(expected),consolaciones_sub11=len(expected)-2,
                coeficiente_determinante=decision['criterion'],clasificaciones=len(tables),
                simulacion='Resultados ficticios sobre el inventario real. No certifica viabilidad horaria.')


def main():
    teams,groups,fixtures = load()
    report = audit(teams,groups,fixtures)
    with psycopg.connect(DSN,row_factory=dict_row) as db:
        assert db.info.dbname=='trofeu_cert_calendario_oficial_local'
        initial = db.execute('select id,kickoff_at,status from public.matches order by id').fetchall()
        assert all(r['kickoff_at'] is None and r['status']=='scheduled' for r in initial)
        assert not db.execute('select 1 from public.players limit 1').fetchone()
        assert not db.execute('select 1 from public.match_events limit 1').fetchone()
        db.rollback()
        for branch in 'ABC':
            result = exercise(db,branch,teams,groups,fixtures,report['sub11'][branch])
            db.rollback()
            assert db.execute('select id,kickoff_at,status from public.matches order by id').fetchall()==initial
            db.rollback()
            print(json.dumps({**result,'reversion_verificada':True},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
