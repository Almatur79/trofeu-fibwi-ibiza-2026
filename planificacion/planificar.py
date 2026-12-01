"""Planificación CP-SAT del Trofeu fibwi Ibiza. Solo utiliza archivos locales."""
import argparse
import json
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path

from ortools.sat.python import cp_model

ROOT = Path(__file__).parent
WINDOWS = [(0,900,1020),(1,540,810),(1,930,1140),(2,540,810),(2,930,1080)]
MIXED = ('putxet','josep','rafel','canto')
VENUES = dict(zip((*MIXED,'antoni','kiko'),('Es Putxet','Sant Josep','Sant Rafel','Can Cantó','Sant Antoni','Kiko Serra')))
FINAL = {'putxet','antoni','josep'}
LOCAL = {
 'cadete':{2,4,5,7,8,9}, 'infantil':{2,4,5,6,7,9,10,11},
 'u9':{1,2,3,4,6}, 'u10':{2,3,4}, 'u11':set(range(2,13)), 'u12':{3,4,7,8,9}
}
TRAVEL = 45

def load():
    data=json.loads((ROOT/'datos.json').read_text())
    matches={m['id']:m for m in data['matches']}
    teams={t['id']:t for t in data['teams']}
    groups=defaultdict(list)
    for t in teams.values():
        groups[t['category_id'],t['group_name']].append(t['id'])
    return data,matches,teams,groups

def duration(cat, compact=False):
    return (44 if compact else 50) if cat in ('cadete','infantil') else (42 if compact else 45)

def line(m):
    return m['group_name'] if m['category_id'] in ('cadete','infantil') and m['phase']=='group' else 'X'

def paths(matches,teams,groups):
    bycat=defaultdict(list)
    for m in matches.values():
        bycat[m['category_id']].append(m)
    for t,team in teams.items():
        cat,group=team['category_id'],team['group_name']
        known={m['id'] for m in bycat[cat] if t in (m['home_team_id'],m['away_team_id'])}
        for rank,win in product(range(1,1+len(groups[cat,group])),(True,False)):
            src=f'{rank}{group}'
            direct=[m['id'] for m in bycat[cat] if src in (m['home_source'],m['away_source'])]
            refs={('W:' if win else 'L:')+i for i in direct}
            following=[m['id'] for m in bycat[cat] if refs.intersection((m['home_source'],m['away_source']))]
            yield t,rank,win,known.union(direct,following)

def before(a,b):
    if a['phase']=='group' and b['phase']!='group':
        return True
    return 'W:'+a['id'] in (b['home_source'],b['away_source']) or 'L:'+a['id'] in (b['home_source'],b['away_source'])

def build(compact=False, flexible=False, hard_stay=False, optimize=False, knockout_day29=False):
    data,matches,teams,groups=load()
    model=cp_model.CpModel()
    begin,day,venue={}, {}, {}
    opts, resources, choice = {}, defaultdict(list), {}
    open_day={}
    costs=defaultdict(list)
    for m in matches.values():
        mid,cat,phase=m['id'],m['category_id'],m['phase']
        d=duration(cat,compact)
        f11=cat in ('cadete','infantil')
        begin[mid]=model.NewIntVar(0,3960,mid)
        day[mid]=model.NewIntVar(0,2,'día '+mid)
        venue[mid]=model.NewIntVar(0,5,'sede '+mid)
        selected=[]
        for w,(di,lo,hi) in enumerate(WINDOWS):
            if knockout_day29 and phase!='group' and di!=2:
                continue
            if phase=='final' and w!=4:
                continue
            # Rejilla regular, más un minuto para la restricción del CE Cide.
            times=set(range(lo,hi-d+1,d))
            if w==4 and not f11:
                times.update(t+1 for t in tuple(times) if t+1+d<=hi)
            if flexible:
                times.update(range(lo,hi-d+1,5))
            cide_can_play = cat=='u11' and (phase!='group' or 'u11-03' in (m['home_team_id'],m['away_team_id']))
            if cide_can_play and w==4:
                times.discard(930)
            for vi,v in enumerate(VENUES):
                if (not f11 and v not in MIXED) or (phase=='final' and v not in FINAL):
                    continue
                key=(cat,line(m),di,vi)
                if key not in choice:
                    choice[key]=model.NewBoolVar('categoría/sede '+str(key))
                for pitch in ([0] if f11 else [1,2]):
                    if not times:
                        continue
                    present=model.NewBoolVar(f'{mid} {w} {v} {pitch}')
                    selected.append(present)
                    opts[mid,w,v,pitch]=present
                    model.AddImplication(present,choice[key])
                    model.Add(day[mid]==di).OnlyEnforceIf(present)
                    model.Add(venue[mid]==vi).OnlyEnforceIf(present)
                    model.AddLinearExpressionInDomain(begin[mid],cp_model.Domain.FromValues([di*1440+t for t in sorted(times)])).OnlyEnforceIf(present)
                    interval=model.NewOptionalFixedSizeIntervalVar(begin[mid],d,present,f'{mid} {w} {v} {pitch}')
                    for lane in ([1,2] if f11 else [pitch]):
                        resources[v,lane].append(interval)
                    if optimize:
                        if phase=='group' and di==0 and any(int(m[k+'_team_id'][-2:]) not in LOCAL[cat] for k in ('home','away')):
                            costs['insular'].append(present)
                        if phase=='group' and cat in ('u11','u12') and pitch != (1 if m['group_name']=='A' else 2):
                            costs['campo'].append(present)
                        if v not in ('rafel','antoni') and phase=='group' and any(teams[m[k+'_team_id']]['name']=='CF Sant Rafel' for k in ('home','away')):
                            costs['rafel'].append(present)
        model.AddExactlyOne(selected)
    for c,l,di,vi in choice:
        linked=[x for (mid,w,v,p),x in opts.items() if matches[mid]['category_id']==c and line(matches[mid])==l and WINDOWS[w][0]==di and list(VENUES).index(v)==vi]
        model.AddBoolOr(linked).OnlyEnforceIf(choice[c,l,di,vi])
    for c,l,di in sorted({k[:3] for k in choice}):
        day_choices=[x for k,x in choice.items() if k[:3]==(c,l,di)]
        flag=model.NewBoolVar(str((c,l,di)))
        model.Add(sum(day_choices)==flag)
        open_day[c,l,di]=flag
    for (c,l,di,vi),x in choice.items():
        for nd in range(di+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                y=choice.get((c,nl,nd,vi))
                if y is None:
                    continue
                middle=[flag for (cat,ln,k),flag in open_day.items() if cat==c and ln in (l,nl,'X') and di<k<nd]
                model.AddBoolOr([x.Not(),y.Not(),*middle])
    for intervals in resources.values():
        model.AddNoOverlap(intervals)
    scenarios=list(paths(matches,teams,groups))
    buddies=defaultdict(set)
    possible=defaultdict(set)
    for team,rank,win,ids in scenarios:
        for i in ids:
            possible[i].add(team)
        for i,j in combinations(sorted(ids),2):
            buddies[i,j].add(team)
    for (i,j),_ in buddies.items():
        a,b=matches[i],matches[j]
        gap=2*duration(a['category_id'],compact)
        if before(a,b):
            model.Add(begin[j]>=begin[i]+gap)
        elif before(b,a):
            model.Add(begin[i]>=begin[j]+gap)
        else:
            order=model.NewBoolVar('orden '+i+' '+j)
            model.Add(begin[j]>=begin[i]+gap).OnlyEnforceIf(order)
            model.Add(begin[i]>=begin[j]+gap).OnlyEnforceIf(order.Not())
        if line(a)!=line(b):
            if hard_stay:
                model.Add(venue[i]==venue[j]).OnlyEnforceIf(same(model,day[i],day[j]))
            elif optimize:
                same_day=same(model,day[i],day[j])
                same_venue=same(model,venue[i],venue[j])
                penalty=model.NewBoolVar('traslado '+i+' '+j)
                model.AddBoolOr([same_day.Not(),same_venue,penalty])
                costs['traslado'].append(penalty)
        if optimize:
            # Franja final viable de mañana y primera de tarde por modalidad.
            d=duration(a['category_id'],compact)
            for morning,afternoon in ((1,2),(3,4)):
                di,lo,hi=WINDOWS[morning]
                last=lo+(hi-lo-d)//d*d+di*1440
                first=WINDOWS[afternoon][1]+di*1440
                for x,y in ((i,j),(j,i)):
                    penalty=model.NewBoolVar('comida '+x+' '+y)
                    model.AddBoolOr([same(model,begin[x],last).Not(),same(model,begin[y],first).Not(),penalty])
                    costs['comida'].append(penalty)
    # Se exige el cierre de cada grupo que alimenta directamente un cruce.
    for b in matches.values():
        for source in (b['home_source'],b['away_source']):
            if not source or ':' in source:
                continue
            for a in matches.values():
                if a['category_id']==b['category_id'] and a['phase']=='group' and a['group_name']==source[-1]:
                    model.Add(begin[b['id']]>=begin[a['id']]+duration(a['category_id'],compact))
    genova=[t for t in teams if teams[t]['name']=='CD Génova']
    assert len(genova)==2
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in genova)):
        order=model.NewBoolVar('Génova '+i+' '+j)
        distinct=same(model,venue[i],venue[j]).Not()
        di,dj=(duration(matches[k]['category_id'],compact) for k in (i,j))
        model.Add(begin[j]>=begin[i]+di).OnlyEnforceIf(order)
        model.Add(begin[i]>=begin[j]+dj).OnlyEnforceIf(order.Not())
        model.Add(begin[j]>=begin[i]+di+TRAVEL).OnlyEnforceIf([order,distinct])
        model.Add(begin[i]>=begin[j]+dj+TRAVEL).OnlyEnforceIf([order.Not(),distinct])
    for game in matches.values():
        if game['phase']=='group' or game['category_id']!='u11':
            continue
        assert 'u11-03' in possible[game['id']]
    if optimize:
        weights={'traslado':30,'insular':20,'comida':10,'rafel':4,'campo':1}
        model.Minimize(sum(weights[k]*sum(v) for k,v in costs.items()))
    return model,begin,opts,costs

def same(model,x,y):
    b=model.NewBoolVar('igual')
    model.Add(x==y).OnlyEnforceIf(b)
    model.Add(x!=y).OnlyEnforceIf(b.Not())
    return b

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--compacto',action='store_true')
    parser.add_argument('--flexible',action='store_true')
    parser.add_argument('--sin-traslados',action='store_true')
    parser.add_argument('--optimizar',action='store_true')
    parser.add_argument('--eliminatorias-solo-29',action='store_true')
    parser.add_argument('--segundos',type=int,default=120)
    parser.add_argument('--salida',default='solucion.json')
    parser.add_argument('--pista')
    args=parser.parse_args()
    model,begin,opts,costs=build(args.compacto,args.flexible,args.sin_traslados,args.optimizar,args.eliminatorias_solo_29)
    if args.pista:
        for mid,(t,w,v,p) in json.loads(Path(args.pista).read_text())['partidos'].items():
            model.AddHint(begin[mid],t)
            model.AddHint(opts[mid,w,v,p],1)
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=args.segundos
    solver.parameters.num_search_workers=8
    status=solver.Solve(model)
    print(solver.StatusName(status),solver.WallTime(),flush=True)
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        result={mid:[solver.Value(begin[mid]),w,v,p] for (mid,w,v,p),x in opts.items() if solver.Value(x)}
        print(len(result),{k:sum(solver.Value(x) for x in v) for k,v in costs.items()},flush=True)
        Path(args.salida).write_text(json.dumps({'compacto':args.compacto,'estado':solver.StatusName(status),'partidos':result},indent=2))
    else:
        raise SystemExit(2)

if __name__=='__main__':
    main()
