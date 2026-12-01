"""Reasigna jornadas de grupo mediante permutaciones válidas del todos contra todos."""
import argparse
import json
from itertools import permutations
from collections import defaultdict
from pathlib import Path

from ortools.sat.python import cp_model
from optimizar import sporting_data,LOCAL,travel_time

def key(m):
    return tuple(sorted((m['home_team_id'],m['away_team_id'])))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('salida',type=Path)
    parser.add_argument('--prioridad',choices=['insular','rafel'],default='insular')
    args=parser.parse_args()
    base=json.loads(args.base.read_text())
    _,matches,teams,groups,_,_,_=sporting_data()
    schedules=base['partidos']
    bygroup=defaultdict(list)
    for i,m in matches.items():
        if m['phase']=='group':
            bygroup[m['category_id'],m['group_name']].append(i)
    model=cp_model.CpModel()
    candidates={}
    scores=[]
    protected={'cad-02','u11-02','u11-03'}
    for g,ids in bygroup.items():
        cat,_=g
        teams_in=sorted(groups[g])
        movable=[t for t in teams_in if t not in protected]
        catalogue=defaultdict(list)
        for i in ids:
            catalogue[key(matches[i])].append(i)
        options=[]
        for perm in permutations(movable):
            change=dict(zip(movable,perm))
            assignment={}
            points=0
            moved=0
            for pair,originals in catalogue.items():
                target=tuple(sorted(change.get(t,t) for t in pair))
                mapped=catalogue.get(target,[])
                if len(originals)!=len(mapped):
                    break
                for old,new in zip(sorted(originals),sorted(mapped)):
                    assignment[new]=schedules[old]
                    t,w,v,p=schedules[old]
                    local=all(int(x[-2:]) in LOCAL[cat] for x in target)
                    distance=(travel_time(v,'rafel')-15 if v!='rafel' else 0)
                    points+=(500 if args.prioridad=='insular' else 100)*int(local and w==0)
                    if any(teams[x]['name']=='CF Sant Rafel' for x in target):
                        points-=(1 if args.prioridad=='insular' else 20)*distance
                    moved+=old!=new
            if len(assignment)!=len(ids):
                continue
            b=model.NewBoolVar(str(g))
            options.append(b)
            candidates[b.Index()]=(b,assignment)
            scores.append((10*points-moved)*b)
        model.AddExactlyOne(options)
    model.Maximize(sum(scores))
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=10
    solver.parameters.num_search_workers=1
    status=solver.Solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        raise SystemExit(solver.StatusName(status))
    out=dict(base)
    out['partidos']=dict(schedules)
    for b,a in candidates.values():
        if solver.Value(b):
            out['partidos'].update(a)
    out['estado']=solver.StatusName(status)
    out['segundos']=round(solver.WallTime(),2)
    out['ajustes']=dict(out['ajustes'],mode='permutar grupos',priority=args.prioridad)
    args.salida.write_text(json.dumps(out,indent=2))
    print(args.salida,out['estado'],flush=True)

if __name__=='__main__':
    main()
