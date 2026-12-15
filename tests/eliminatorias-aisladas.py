"""Simula en memoria las tres ramas con el inventario aprobado y exporta las vistas."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'planificador'), str(ROOT/'docs/certificacion/calendario-oficial')]
from validar import load, audit
from competicion import matches_with_results, score_update, u11_second


def rehearse(branch, fixtures, groups, expected, by_line):
    results = {}
    for mid, row in fixtures.items():
        if row['phase'] != 'group':
            continue
        category,group = row['category_id'],row['group_name']
        order = groups[category,group]
        home,away = (order.index(row[side+'_team_id']) for side in ('home','away'))
        margin = 4 if category=='u11' and group==branch else 1
        score = (margin,0) if home<away else (0,margin)
        if category=='u11' and group=='A' and branch!='A' and {home,away}=={1,4}:
            score = (1,1)
        results[mid] = score_update(row,dict(status='finished',home_score=score[0],away_score=score[1]))

    rows,tables = matches_with_results(None,results,{},fixtures)
    decision = u11_second(tables)
    assert decision['group']==branch
    for planned in expected:
        for side,key in [('home','local'),('away','visitante')]:
            rank,group=planned[key]
            assert rows[by_line[planned['fila']]][side+'_team_id']==tables['u11',group]['rows'][int(rank)-1]['team']

    for phase in ('semifinal','third_place','consolation','final'):
        for mid,row in rows.items():
            if row['phase']==phase:
                assert row['home_team_id'] and row['away_team_id']
                results[mid]=score_update(row,dict(status='finished',home_score=1,away_score=1,home_penalties=6,away_penalties=5))
        rows,tables=matches_with_results(None,results,{},fixtures)

    for mid,row in rows.items():
        assert row['status']=='finished'
        for key in ('kickoff_at','pitch_id','home_source','away_source'):
            assert row[key]==fixtures[mid][key]
        if row['phase'] in ('final','third_place'):
            for side in ('home','away'):
                source=row[side+'_source']
                semifinal=rows[source[2:]]
                advancing='home' if source.startswith('W:') else 'away'
                assert row[side+'_team_id']==semifinal[advancing+'_team_id']
    assert len(rows)==140 and sum(row['phase']=='final' for row in rows.values())==6
    return {'matches':list(rows.values()),'u11Second':decision}


def main(directory):
    teams,groups,inventory=load()
    expected=audit(teams,groups,inventory)['sub11']
    fixtures={mid:{**entry[0],'status':'scheduled','scoring_mode':'manual','home_score':None,
                   'away_score':None,'home_penalties':None,'away_penalties':None} for mid,entry in inventory.items()}
    by_line={entry[1]:mid for mid,entry in inventory.items()}
    directory.mkdir(parents=True,exist_ok=True)
    for branch in 'ABC':
        result=rehearse(branch,fixtures,groups,expected[branch],by_line)
        (directory/f'{branch}.json').write_text(json.dumps(result,default=lambda value:value.isoformat()))
        print(f'Rama {branch}: 140 partidos, seis finales y {len(expected[branch])-2} consolaciones Sub-11 comprobadas.')


if __name__=='__main__':
    main(Path(sys.argv[1]))
