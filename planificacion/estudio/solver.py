"""Modelo de estudio de escenarios con OR-Tools CP-SAT."""
import argparse
from dataclasses import asdict,replace
import json
from collections import defaultdict
from itertools import combinations,product
from pathlib import Path

from ortools.sat.python import cp_model

from escenarios import SCENARIOS,Scenario,windows,travel_time
from deporte import FINAL,LOCAL,MIXED,VENUES,before,load,paths

SITES=tuple(VENUES)
F11={'cadete','infantil'}

def length(cat,compact):
    return (44 if compact else 50) if cat in F11 else (42 if compact else 45)

def group_line(m,sc):
    c=m['category_id']
    if m['phase']=='group' and (c in F11 or c=='u11' and sc.a11):
        return m['group_name']
    return 'X'

def max_sites(c,l,di,sc):
    if sc.travel and di==2:
        return 6
    if c=='cadete' and l=='X' and sc.cad:
        return 2
    return 1

def optimize(sc,compact,grid,secs,seed,warm=None,base_rest=False,template=None,rectangles=False,slots=False,categories=None,preferences=False,locked=None,site_first=False,minimize_changes=False):
    data,matches,teams,groups=load()
    if categories:
        matches={i:m for i,m in matches.items() if m['category_id'] in categories}
        teams={i:t for i,t in teams.items() if t['category_id'] in categories}
    hours=windows(sc)
    model=cp_model.CpModel()
    equal={}
    def same(model,x,y):
        key=(x.Index(),('c',y) if isinstance(y,int) else ('v',y.Index()))
        if key not in equal:
            flag=model.NewBoolVar('igual')
            model.Add(x==y).OnlyEnforceIf(flag)
            model.Add(x!=y).OnlyEnforceIf(flag.Not())
            equal[key]=flag
        return equal[key]
    begin,window,day,venue={}, {}, {}, {}
    rest_blocks={}
    group_line_book=defaultdict(list)
    trajectories=set()
    opts,resources,located= {},defaultdict(list),defaultdict(list)
    totals=defaultdict(list)
    in_window={}
    xs,ys=[],[]
    blocked=defaultdict(list)
    kickoff_boundaries=set()
    costs=defaultdict(list)
    # Calculate feasible positions and all possible team paths once.
    possible=defaultdict(set)
    pairs=set()
    for team,rank,win,ids in paths(matches,teams,groups):
        for i in ids:
            possible[i].add(team)
        pairs.update(combinations(sorted(ids),2))
        trajectories.add(tuple(sorted(ids)))
    for mid,m in matches.items():
        c=m['category_id']
        d=length(c,compact)
        f11=c in F11
        sites=(list(FINAL & (set(SITES) if f11 else set(MIXED))) if m['phase']=='final'
               else SITES if f11 else MIXED)
        sites=sorted(sites,key=SITES.index)
        allowed=[]
        for w,(di,lo,hi) in enumerate(hours):
            if m['phase']=='final' and w!=4:
                continue
            if m['phase']!='group' and di==0:
                continue
            rel=set(range(lo,hi-d+1,d))
            if grid=='five':
                rel.update(range(lo,hi-d+1,5))
            elif grid=='minute':
                rel.update(range(lo,hi-d+1))
            if w==4 and 'u11-03' in possible[mid]:
                if 930 in rel and 931+d<=hi:
                    rel.add(931)
                rel.discard(930)
            if w==4 and c=='u11':
                rel.update(t+1 for t in list(rel) if t+1+d<=hi)
            allowed.extend((di*1440+t,w,di) for t in sorted(rel))
        begin[mid]=model.NewIntVarFromDomain(cp_model.Domain.FromValues([t for t,_,_ in allowed]),mid)
        window[mid]=model.NewIntVar(0,4,'franja '+mid)
        day[mid]=model.NewIntVar(0,2,'día '+mid)
        venue[mid]=model.NewIntVarFromDomain(cp_model.Domain.FromValues([SITES.index(v) for v in sites]),'sede '+mid)
        for w in set(w for _,w,_ in allowed):
            flag=same(model,window[mid],w)
            model.Add(day[mid]==hours[w][0]).OnlyEnforceIf(flag)
            model.AddLinearExpressionInDomain(begin[mid],cp_model.Domain.FromValues([t for t,j,_ in allowed if j==w])).OnlyEnforceIf(flag)
            in_window[mid,w]=flag
        rest=length(c,False) if base_rest else d
        rest_blocks[mid]=model.NewFixedSizeIntervalVar(begin[mid],d+rest,mid+' descanso')
        if m['phase']=='group':
            group_line_book[c,group_line(m,sc)].append(model.NewFixedSizeIntervalVar(begin[mid],d,mid+' grupo'))
        if m['phase']=='final':
            model.Add(window[mid]==4)
        elif m['phase']!='group':
            model.Add(window[mid]>=1)
        time_flags={t:same(model,begin[mid],t) for t,_,_ in allowed} if slots else {}
        kickoff_boundaries.update(time_flags)
        options=[]
        axis=model.NewIntVar(0,11,'carril '+mid) if rectangles else None
        for v in sites:
            vi=SITES.index(v)
            on_site=same(model,venue[mid],vi)
            for di in range(3):
                if not any(k==di for _,_,k in allowed):
                    continue
                on_day=same(model,day[mid],di)
                assignment=model.NewBoolVar('actividad '+mid+' '+v+str(di))
                model.AddBoolAnd([on_site,on_day]).OnlyEnforceIf(assignment)
                model.AddBoolOr([on_site.Not(),on_day.Not(),assignment])
                located[c,group_line(m,sc),di,v].append(assignment)
                if c in F11:
                    totals['f11',di,v].append(assignment)
                else:
                    totals['small',di,v].append(assignment)
            for w in range(5):
                if (mid,w) not in in_window:
                    continue
                holds=model.NewBoolVar('cupos '+mid+' '+v+str(w))
                on_window=in_window[mid,w]
                model.AddBoolAnd([on_site,on_window]).OnlyEnforceIf(holds)
                model.AddBoolOr([on_site.Not(),on_window.Not(),holds])
                totals[int(f11),w,v].append(holds)
            for p in ([0] if f11 else [1,2]):
                present=model.NewBoolVar(f'{mid} {v} {p}')
                opts[mid,v,p]=present
                options.append(present)
                model.AddImplication(present,on_site)
                if slots:
                    for tick,time_flag in time_flags.items():
                        assign=model.NewBoolVar('bloque '+mid)
                        model.AddBoolAnd([present,time_flag]).OnlyEnforceIf(assign)
                        model.AddBoolOr([present.Not(),time_flag.Not(),assign])
                        for lane in ([1,2] if f11 else [p]):
                            blocked[v,lane].append((tick,tick+d,assign))
                elif rectangles:
                    model.Add(axis==vi*2+(p-1 if p else 0)).OnlyEnforceIf(present)
                else:
                    it=model.NewOptionalFixedSizeIntervalVar(begin[mid],d,present,f'{mid} {v} {p}')
                    for lane in ([1,2] if f11 else [p]):
                        resources[v,lane].append(it)
                if not f11 and c in ('u11','u12') and m['phase']=='group' and p!=(1 if m['group_name']=='A' else 2):
                    costs['campo'].append(present)
            if v not in ('rafel','antoni') and any(teams[t]['name']=='CF Sant Rafel' for t in possible[mid]):
                costs['rafel'].append(on_site)
        model.AddExactlyOne(options)
        if rectangles:
            xs.append(model.NewFixedSizeIntervalVar(begin[mid],d,mid))
            ys.append(model.NewFixedSizeIntervalVar(axis,2 if f11 else 1,mid+' carril'))
        if m['phase']=='group' and any(int(m[k+'_team_id'][-2:]) not in LOCAL[c] for k in ('home','away')):
            costs['insular'].append(same(model,day[mid],0))
    for w,(_,lo,hi) in enumerate(hours):
        for v in SITES:
            large=totals[1,w,v]
            small=totals[0,w,v]
            big_d=length('cadete',compact)
            small_d=length('u11',compact)
            model.Add(sum(large)<=(hi-lo)//big_d)
            model.Add(sum(small)<=2*((hi-lo)//small_d))
            model.Add(2*big_d*sum(large)+small_d*sum(small)<=2*(hi-lo))
    loc={}
    for k,options in located.items():
        loc[k]=model.NewBoolVar('sede '+str(k))
        model.AddMaxEquality(loc[k],options)
    flags={key:model.NewBoolVar('cambio '+key) for key in 'ABDEF'} if minimize_changes else {}
    if flags:
        for i,m in matches.items():
            d=length(m['category_id'],compact)
            for w,key,cutoff in ((3,'E',810),(4,'F',1080)):
                cap=model.Add(begin[i]+d<=2880+cutoff)
                if (i,w) in in_window:
                    cap.OnlyEnforceIf([in_window[i,w],flags[key].Not()])
                else:
                    cap.OnlyEnforceIf(False)
        if sc.a11:
            unions={}
            for di in range(3):
                uses=[]
                for v in SITES:
                    parts=[bit for (cat,l,day,vv),bit in loc.items() if cat=='u11' and day==di and vv==v]
                    if not parts:
                        continue
                    u=model.NewBoolVar('Sub11 en '+v+str(di))
                    model.AddMaxEquality(u,parts)
                    uses.append(u)
                    unions[di,v]=u
                model.Add(sum(uses)<=1).OnlyEnforceIf([flags['B'].Not()]+([flags['D'].Not()] if di==2 else []))
            for (di,v),u in unions.items():
                for step in (1,2):
                    other=unions.get((di+step,v))
                    if other is None:
                        continue
                    middle=[b for (day,vv),b in unions.items() if di<day<di+step]
                    model.AddBoolOr([u.Not(),other.Not(),flags['B'],*middle])
    active={}
    for c,l,di in sorted({k[:3] for k in loc}):
        choices=[v for k,v in loc.items() if k[:3]==(c,l,di)]
        flag=model.NewBoolVar(str((c,l,di)))
        model.AddMaxEquality(flag,choices)
        model.Add(sum(choices)<=max_sites(c,l,di,sc))
        if flags:
            if sc.travel and di==2:
                normal=model.Add(sum(choices)<=(2 if c=='cadete' and l=='X' and sc.cad else 1))
                normal.OnlyEnforceIf(flags['D'].Not())
            if c=='cadete' and l=='X' and sc.cad:
                model.Add(sum(choices)<=1).OnlyEnforceIf([flags['A'].Not()]+([flags['D'].Not()] if di==2 else []))
        active[c,l,di]=flag
    for (c,l,di,v),x in loc.items():
        for nd in range(di+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                y=loc.get((c,nl,nd,v))
                if y is not None:
                    middle=[flag for (cat,ln,k),flag in active.items() if cat==c and ln in (l,nl,'X') and di<k<nd]
                    model.AddBoolOr([x.Not(),y.Not(),*middle])
    if not (locked or warm or preferences or template):
        for (c,g),members in groups.items():
            first=[]
            for team in sorted(members):
                if team not in teams or team in ('cad-02','u11-02','u11-03'):
                    continue
                games=[begin[i] for i,m in matches.items() if m['phase']=='group' and team in (m['home_team_id'],m['away_team_id'])]
                earliest=model.NewIntVar(0,4200,'primer partido '+team)
                model.AddMinEquality(earliest,games)
                first.append(earliest)
            for x,y in zip(first,first[1:]):
                model.Add(x<=y)
    if template:
        for c,l,di,v in template['sites']:
            for k,chosen in loc.items():
                if k[:3]==(c,l,di) and k[3] not in ([v] if isinstance(v,str) else v):
                    model.Add(chosen==0)
        for i,where in template.get('windows',{}).items():
            if i in window:
                model.AddAllowedAssignments([window[i]],[(w,) for w in where])
        for i,t in template.get('starts',{}).items():
            if i in begin:
                model.Add(begin[i]==t)
    if slots:
        for intervals in blocked.values():
            previous=[]
            for t in sorted(kickoff_boundaries):
                overlap=[flag for start,end,flag in intervals if start<=t<end]
                if len(overlap)>1 and overlap!=previous:
                    model.AddAtMostOne(overlap)
                previous=overlap
    if rectangles:
        model.AddNoOverlap2D(xs,ys)
    for ids in sorted(trajectories):
        model.AddNoOverlap([rest_blocks[i] for i in ids])
    if not sc.travel:
        for (c,l),intervals in group_line_book.items():
            if c in F11:
                model.AddNoOverlap(intervals)
            else:
                model.AddCumulative(intervals,[1]*len(intervals),2)
    for intervals in resources.values():
        model.AddNoOverlap(intervals)
    # Precedence inside groups is required only for the groups feeding each tie.
    for j,b in matches.items():
        for src in (b['home_source'],b['away_source']):
            if not src or ':' in src:
                continue
            for i,a in matches.items():
                if a['category_id']==b['category_id'] and a['phase']=='group' and a['group_name']==src[-1]:
                    model.Add(begin[j]>=begin[i]+length(a['category_id'],compact))
    travel_table=[(i,j,travel_time(a,b)) for i,a in enumerate(SITES) for j,b in enumerate(SITES)]
    def transfer(i,j):
        mins=model.NewIntVar(0,45,'traslado '+i+' '+j)
        model.AddAllowedAssignments([venue[i],venue[j],mins],travel_table)
        return mins
    for i,j in sorted(pairs):
        a,b=matches[i],matches[j]
        c=a['category_id']
        d=length(c,compact)
        rest=length(c,False) if base_rest else d
        split=group_line(a,sc)!=group_line(b,sc) or max_sites(c,group_line(a,sc),2,sc)>1
        if split:
            drive=transfer(i,j)
        if split and preferences:
            moved=model.NewBoolVar('viaje '+i+' '+j)
            model.AddBoolOr([same(model,day[i],day[j]).Not(),same(model,venue[i],venue[j]),moved])
            costs['viaje'].append(moved)
        if not split:
            drive=0
        if not split and not (before(a,b) or before(b,a)) and not preferences:
            continue
        if before(a,b):
            order=True
        elif before(b,a):
            order=False
        else:
            order=model.NewBoolVar('orden '+i+' '+j)
        for early,late,lit in ((i,j,order),(j,i,not order if isinstance(order,bool) else order.Not())):
            if lit is False:
                continue
            for gap in (rest,drive) if split else (rest,):
                cut=model.Add(begin[late]>=begin[early]+d+gap)
                if lit is not True:
                    cut.OnlyEnforceIf(lit)
        for morning,afternoon in (((1,2),(3,4)) if preferences else ()):
            di,lo,hi=hours[morning]
            threshold=di*1440+hi-2*d+1
            first=di*1440+hours[afternoon][1]+d
            for x,y in ((i,j),(j,i)):
                penalty=model.NewBoolVar('mediodía '+x+' '+y)
                last=model.NewBoolVar('último '+x)
                model.Add(begin[x]>=threshold).OnlyEnforceIf(last)
                model.Add(begin[x]<threshold).OnlyEnforceIf(last.Not())
                early=model.NewBoolVar('primero '+y)
                model.Add(begin[y]<first).OnlyEnforceIf(early)
                model.Add(begin[y]>=first).OnlyEnforceIf(early.Not())
                model.AddBoolOr([same(model,window[x],morning).Not(),same(model,window[y],afternoon).Not(),last.Not(),early.Not(),penalty])
                costs['comida'].append(penalty)
    if sc.genova and all(c in {m['category_id'] for m in matches.values()} for c in ('u11','cadete')):
        genova=[t for t in teams if teams[t]['name']=='CD Génova']
        assert len(genova)==2
        for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in genova)):
            order=model.NewBoolVar('Génova '+i+' '+j)
            drive=transfer(i,j)
            for a,b,lit in ((i,j,order),(j,i,order.Not())):
                d=length(matches[a]['category_id'],compact)
                model.Add(begin[b]>=begin[a]+d+drive).OnlyEnforceIf(lit)
    if locked:
        for mid,(t,w,v,p) in locked["partidos"].items():
            model.Add(begin[mid]==t)
            model.Add(window[mid]==w)
            model.Add(opts[mid,v,p]==1)
    if warm:
        for mid,(t,w,v,p) in warm['partidos'].items():
            model.AddHint(begin[mid],t)
            model.AddHint(window[mid],w)
            model.AddHint(venue[mid],SITES.index(v))
            model.AddHint(opts[mid,v,p],1)
    if preferences or flags:
        weights={'viaje':100,'comida':20,'insular':10,'rafel':4,'campo':1}
        model.Minimize(10000000*sum(flags.values())+sum(weights[k]*sum(v) for k,v in costs.items()))
    if site_first:
        model.AddDecisionStrategy(list(loc.values()),cp_model.CHOOSE_FIRST,cp_model.SELECT_MAX_VALUE)
        order=[begin[i] for i,m in matches.items() if m['phase']!='group']+[begin[i] for i,m in matches.items() if m['phase']=='group']
        model.AddDecisionStrategy(order,cp_model.CHOOSE_MIN_DOMAIN_SIZE,cp_model.SELECT_MIN_VALUE)
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=secs
    solver.parameters.num_search_workers=2
    solver.parameters.linearization_level=2
    if site_first:
        solver.parameters.search_branching=cp_model.FIXED_SEARCH
    solver.parameters.random_seed=seed
    if warm:
        solver.parameters.repair_hint=True
        solver.parameters.hint_conflict_limit=20000
    status=solver.Solve(model)
    result={'condiciones':asdict(sc),'compacto':compact,'descanso_referencia':base_rest,'rejilla':grid,'estado':solver.StatusName(status),
            'segundos':round(solver.WallTime(),2)}
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        if flags:
            result['interruptores']=[k for k,v in flags.items() if solver.Value(v)]
            result['objetivo']=solver.ObjectiveValue()
            result['cota']=solver.BestObjectiveBound()
        result['partidos']={mid:[solver.Value(begin[mid]),solver.Value(window[mid]),v,p] for (mid,v,p),x in opts.items() if solver.Value(x)}
        assert len(result['partidos'])==len(matches)
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('escenario',choices=[*SCENARIOS,'G'])
    parser.add_argument('--combinacion',nargs='*',choices=list('ABCDEF'))
    parser.add_argument('--salida',type=Path,required=True)
    parser.add_argument('--segundos',type=int,default=80)
    parser.add_argument('--semilla',type=int,default=31)
    parser.add_argument('--referencia',action='store_true')
    parser.add_argument('--descanso-referencia',action='store_true')
    parser.add_argument('--rejilla',choices=['regular','five','minute'],default='regular')
    parser.add_argument('--pista',type=Path)
    parser.add_argument('--fijar',type=Path)
    parser.add_argument('--plantilla',type=Path)
    parser.add_argument('--rectangulos',action='store_true')
    parser.add_argument('--casillas',action='store_true')
    parser.add_argument('--sedes-primero',action='store_true')
    parser.add_argument('--categorias',nargs='+')
    parser.add_argument('--preferencias',action='store_true')
    parser.add_argument('--minimizar-cambios',action='store_true')
    parser.add_argument('--ampliacion-manana',type=int)
    parser.add_argument('--ampliacion-tarde',type=int)
    a=parser.parse_args()
    sc=SCENARIOS.get(a.escenario,Scenario())
    if a.escenario=='G':
        keys=set(a.combinacion or ['A','E'])
        sc=Scenario(bool(keys&{'A','C'}),bool(keys&{'B','C'}),'D' in keys,30 if 'E' in keys else 0,60 if 'F' in keys else 0)
    if a.ampliacion_manana is not None:
        sc=replace(sc,morning=a.ampliacion_manana)
    if a.ampliacion_tarde is not None:
        sc=replace(sc,afternoon=a.ampliacion_tarde)
    template=json.loads(a.plantilla.read_text()) if a.plantilla else None
    locked=json.loads(a.fijar.read_text()) if a.fijar else None
    warm=json.loads(a.pista.read_text()) if a.pista else None
    outcome=optimize(sc,not a.referencia,a.rejilla,a.segundos,a.semilla,warm,a.descanso_referencia,template,a.rectangulos,a.casillas,a.categorias,a.preferencias,locked,a.sedes_primero,a.minimizar_cambios)
    a.salida.write_text(json.dumps(outcome,indent=2))
    print(a.escenario,outcome['estado'],outcome['segundos'],flush=True)

if __name__=='__main__':
    main()
