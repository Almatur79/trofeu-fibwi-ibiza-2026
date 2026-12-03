"""Reproducible, differentially checked full tournaments."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import oraculo as ref
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from acta import totals
from competicion import matches_with_results, score_update

SEED=2026122902
TOURNAMENTS=10000
FIELDS=('home_score','away_score','home_fair_play','away_fair_play')
GROUP_FIXTURES=[(i,m) for i,m in ref.FIXTURES.items() if m['phase']=='group']
ORDER=('semifinal','consolation','final','third_place')
NAMES=('points','gd','against','fp','played')


def mark(result):
    return {'status':'finished',**dict(zip(FIELDS,result))}


def check_table(groups,expected):
    for key,(blocks,stats) in expected.items():
        rows=groups[key]['rows']
        assert groups[key]['complete'],key
        index=0
        for block in blocks:
            actual=rows[index:index+len(block)]
            assert set(r['team'] for r in actual)==block,(key,block,actual)
            for row in actual:
                assert row['unresolved']==(len(block)>1),(key,row)
                assert tuple(row[n] for n in NAMES)==stats[row['team']],(key,row)
            index+=len(block)
        assert index==len(rows)


def tournament(number,gen,metrics,fingerprint):
    records={}
    for i,m in GROUP_FIXTURES:
        # Explicit variations force matrix corners in addition to chance occurrences.
        shape=number%29
        if shape==0:
            x,y,a,b=0,0,0,0
        elif shape==1:
            x,y,a,b=25,0,0,0
        else:
            x,y,a,b=gen.choices(range(8),k=4)
        records[i]=(x,y,a,b)
        metrics['goleadas']+=abs(x-y)>9
    # Compare one generated acta per tournament. The reference totals are
    # constructed before encoding the individual sporting events.
    mid,game=GROUP_FIXTURES[number%len(GROUP_FIXTURES)]
    local,away=(game[k+'_team_id'] for k in ('home','away'))
    events=[]
    def add(team,kind,player=None,cancelled=False):
        events.append({'team_id':team,'event_type':kind,'player_id':player,'cancelled_at':'ensayo' if cancelled else None})
    x,y,a,b=records[mid]
    for _ in range(x):
        add(local,'goal')
    for _ in range(y):
        add(local,'own_goal')
    add(away,'goal',cancelled=True)
    add(local,'yellow_card','local-1')
    add(local,'second_yellow','local-1')
    add(away,'red_card','away-1')
    records[mid]=(x,y,a+2,b+3)
    for count,team in ((a,local),(b,away)):
        for _ in range(count):
            add(team,'yellow_card')
    output=totals(game,events)
    assert tuple(output[k] for k in FIELDS)==records[mid],(mid,output)
    metrics['actas_con_expulsion_y_anulacion']+=1

    results={k:mark(v) for k,v in records.items()}
    expected={key:ref.rankings(key,records) for key in ref.GROUPS}
    _,computed=matches_with_results(None,results,{})
    check_table(computed,expected)
    metrics['grupos_comparados']+=len(expected)
    # Model a permitted reopening while the dependent fixtures are still pending.
    changed=GROUP_FIXTURES[(number+1)%len(GROUP_FIXTURES)]
    k,m=changed
    group=(m['category_id'],m['group_name'])
    del results[k]
    pending,table=matches_with_results(None,results,{})
    assert not table[group]['complete']
    for i,fixture in pending.items():
        if fixture['category_id']==group[0] and fixture['phase']!='group':
            for side in ('home','away'):
                source=fixture[side+'_source']
                if source and ':' not in source and source[-1]==group[1]:
                    assert fixture[side+'_team_id'] is None,(k,i)
    old=records[k]
    records[k]=(old[1],old[0]+1,old[2],old[3])
    results[k]=mark(records[k])
    expected[group]=ref.rankings(group,records)
    metrics['rectificaciones_simuladas']+=1

    official={}
    for (c,g),(blocks,_) in expected.items():
        for block in blocks:
            metrics['empates_multiples']+=len(block)>=3
        official[c+'-'+g]=[team for block in blocks for team in sorted(block,reverse=bool(number%2))]
    winners={}
    for phase in ORDER:
        rows,computed=matches_with_results(None,results,official)
        if phase=='semifinal':
            _,raw=matches_with_results(None,results,{})
            check_table(raw,expected)
            metrics['grupos_comparados']+=len(expected)
        for key,m in ref.FIXTURES.items():
            if m['phase']!=phase:
                continue
            def team(source):
                if ':' in source:
                    typ,previous=source.split(':',1)
                    return winners[previous][0 if typ=='W' else 1]
                return official[m['category_id']+'-'+source[-1]][int(source[:-1])-1]
            a,b=(team(m[side+'_source']) for side in ('home','away'))
            assert a!=b and (rows[key]['home_team_id'],rows[key]['away_team_id'])==(a,b),(key,a,b)
            home=bool(gen.getrandbits(1))
            payload=mark((4,2,0,0) if home else (2,4,0,0))
            if gen.getrandbits(1):
                payload=mark((2,2,0,0))
                small=gen.randrange(0,12)
                payload.update(zip(('home_penalties','away_penalties'),(small+1,small) if home else (small,small+1)))
                metrics['tandas']+=1
            results[key]=score_update(rows[key],payload)
            winners[key]=(a,b) if home else (b,a)
            metrics['cruces_comparados']+=1
    assert len(results)==146 and len(winners)==32
    metrics['partidos_simulados']+=len(results)
    fingerprint.update(json.dumps([records,official,winners],sort_keys=True).encode())


def main():
    gen=random.Random(SEED)
    metrics=Counter()
    fingerprint=hashlib.sha256()
    start=time.monotonic()
    for i in range(TOURNAMENTS):
        try:
            tournament(i,gen,metrics,fingerprint)
        except Exception as exc:
            raise RuntimeError(f'Discrepancia en torneo {i}, semilla {SEED}') from exc
    print(json.dumps({'semilla':SEED,'torneos_completos':TOURNAMENTS,'discrepancias':0,
                     'huella_sha256':fingerprint.hexdigest(),**metrics,
                     'duracion_segundos':round(time.monotonic()-start,2)},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
