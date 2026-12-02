"""Optimización local del calendario G con CP-SAT."""
import argparse
import json
from itertools import combinations, product
from collections import defaultdict
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
REFERENCE=ROOT.parent/'estudio'
sys.path.insert(0,str(REFERENCE))

from ortools.sat.python import cp_model
from deporte import FINAL,LOCAL,MIXED,VENUES,before,load,paths
from escenarios import Scenario,travel_time,windows
from solver import F11,group_line,max_sites
from logistica import timing

LOCAL={**LOCAL,'u11':LOCAL['u11']-{8}}

def sporting_data():
    data,matches,teams,groups=load()
    trajectories=list(paths(matches,teams,groups))
    possible=defaultdict(set)
    pairs=set()
    for team,_,_,ids in trajectories:
        for i in ids:
            possible[i].add(team)
        pairs.update(combinations(sorted(ids),2))
    return data,matches,teams,groups,trajectories,possible,pairs

def block(m,setup):
    f11=m['category_id'] in F11
    reg=43 if f11 else 39
    turn=setup['turns'][int(f11)]
    penalty=0 if m['phase']=='group' else setup['penalties']
    penalty=max(penalty,setup.get('reserve_by_match',{}).get(m['id'],0))
    if m['phase']=='final':
        penalty=max(penalty,setup.get('final_penalties',0))
    return max(turn,reg+penalty)

def hours(sc,setup):
    spans=windows(sc)
    d,lo,_=spans[2]
    spans[2]=(d,lo,setup['close28'])
    d,lo,_=spans[4]
    spans[4]=(d,lo,setup['close29'])
    spans[0]=(0,setup.get('open27',900),setup.get('close27',1020))
    return spans

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('salida',type=Path)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--estudio',choices=['horario','sedes','carga','conjunto'],default='horario')
    parser.add_argument('--turnos',type=int,nargs=2,default=(45,50))
    parser.add_argument('--penaltis',type=int,default=8)
    parser.add_argument('--penaltis-final',type=int,default=12)
    parser.add_argument('--cierre28',type=int,default=1140)
    parser.add_argument('--cierre29',type=int,default=1140)
    parser.add_argument('--segundos',type=int,default=30)
    parser.add_argument('--prioridad',choices=['cierre','espera','viajes','carga','local','rafel','equilibrado','sedes'],default='equilibrado')
    parser.add_argument('--movilidad',type=int,default=0)
    parser.add_argument('--categorias-moviles',nargs='+')
    parser.add_argument('--concentracion',choices=('flexible','grupos','categorias'),default='flexible')
    parser.add_argument('--sin-separar-sub11',action='store_true')
    parser.add_argument('--max-sedes-grupo29',type=int)
    parser.add_argument('--cide-hasta',type=int,default=975)
    parser.add_argument('--acto',type=int,choices=(1200,1230),required=True)
    parser.add_argument('--montaje',type=int,choices=(90,120),default=120)
    parser.add_argument('--diagnostico-sin-acto',action='store_true')
    parser.add_argument('--semilla',type=int,default=27)
    parser.add_argument('--orden-fijo',action='store_true')
    parser.add_argument('--horas-fijas',action='store_true')
    parser.add_argument('--solo-viabilidad',action='store_true')
    parser.add_argument('--usar-margen-grupos',action='store_true')
    parser.add_argument('--calentamiento',type=int,choices=(5,10),required=True)
    parser.add_argument('--optimizar-huecos-fijos',action='store_true')
    parser.add_argument('--solo-huecos',action='store_true')
    parser.add_argument('--priorizar-comida',action='store_true')
    parser.add_argument('--sin-pista',action='store_true')
    parser.add_argument('--dias-fijos',action='store_true')
    parser.add_argument('--incidencia',type=Path)
    a=parser.parse_args()
    incident=json.loads(a.incidencia.read_text()) if a.incidencia else None
    base=json.loads(a.base.read_text())
    from dataclasses import replace,asdict
    sc=replace(Scenario(**base['condiciones']),a11=not a.sin_separar_sub11)
    old=base['partidos']
    setup={'turns':a.turnos,'penalties':a.penaltis,'final_penalties':a.penaltis_final,'close28':a.cierre28,'close29':a.cierre29,
           'mode':a.estudio,'priority':a.prioridad,'mobility':a.movilidad,'seed':a.semilla,
           'limit':a.segundos,'mobile_categories':a.categorias_moviles,'ceremony':a.acto,'setup_minutes':a.montaje,'diagnostic_only':a.diagnostico_sin_acto,'daily_cap':3,'feasibility_only':a.solo_viabilidad,'fixed_days':a.dias_fijos,'fixed_order':a.orden_fijo,'solo_huecos':a.solo_huecos,'optimizar_huecos_fijos':a.optimizar_huecos_fijos,'priorizar_comida':a.priorizar_comida,'fixed_hours':a.horas_fijas}
    setup.update(open27=870,close27=1080,split27=False,concentration=a.concentracion,cide_until=a.cide_hasta,
                 seed_file=a.base.name,max_group_sites29=a.max_sedes_grupo29,warmup=a.calentamiento,use_group_margin=a.usar_margen_grupos)
    data,matches,teams,groups,trajectories,possible,pairs=sporting_data()
    spans=hours(sc,setup)
    model=cp_model.CpModel()
    begin,window,day,venue={}, {}, {}, {}
    eq={}
    def flag(x,value):
        k=(x.Index(),value)
        if k not in eq:
            b=model.NewBoolVar('igual')
            model.Add(x==value).OnlyEnforceIf(b)
            model.Add(x!=value).OnlyEnforceIf(b.Not())
            eq[k]=b
        return eq[k]
    duration={i:block(m,setup) for i,m in matches.items()}
    occupation={i:(max(d, (43 if matches[i]['category_id'] in F11 else 39)+a.calentamiento) if a.usar_margen_grupos and matches[i]['phase']=='group' else d+a.calentamiento) for i,d in duration.items()}
    rests={i:a.turnos[int(m['category_id'] in F11)] for i,m in matches.items()}
    # In a load-focused neighborhood, free fixtures that touch any overloaded team.
    overload=set()
    for t,_,_,ids in trajectories:
        for d in range(3):
            active=[i for i in ids if old[i][0]//1440==d]
            if len(active)>3:
                overload.update(i for i in active if matches[i]['phase']=='group')
    if a.movilidad:
        for i,m in matches.items():
            if m['phase']=='group' and any(t in {'inf-01','inf-05','u9-01','u11-01'} for t in (m['home_team_id'],m['away_team_id'])):
                overload.add(i)
    resources,activity,opts=defaultdict(list),defaultdict(list),{}
    span_support=defaultdict(list)
    costs=defaultdict(list)
    S=tuple(VENUES)
    for i,m in matches.items():
        t,w0,v0,p0=old[i]
        cat=m['category_id']
        f11=cat in F11
        d=duration[i]
        ws={w0}
        free_cat=not a.categorias_moviles or cat in a.categorias_moviles
        if a.estudio in ('carga','conjunto') and i in overload and free_cat:
            ws=set(range(5))
        elif a.estudio=='conjunto' and m['phase']!='final' and free_cat:
            if w0 in (1,2):
                ws={1,2}
            if w0 in (3,4):
                ws={3,4}
        if a.movilidad>=2 and w0!=0 and m['phase']!='final' and free_cat:
            ws={1,2,3,4}
        if a.movilidad>=3 and m['phase']=='group' and free_cat:
            ws=set(range(5))
        if a.dias_fijos:
            ws.intersection_update(w for w,di,_,_ in [(j,*r) for j,r in enumerate(spans)] if di==t//1440)
        if m['phase']=='final':
            ws={4}
        periods=[(w,*spans[w]) for w in sorted(ws) if spans[w][1]+d<=spans[w][2]]
        if not periods:
            raise ValueError(f'No hay ventana para {i}')
        choices=[(j*1440+lo,j*1440+hi-d) for w,j,lo,hi in periods]
        begin[i]=model.NewIntVarFromDomain(cp_model.Domain.FromIntervals(choices),i)
        if a.horas_fijas:
            model.Add(begin[i]==t)
        window[i]=model.NewIntVarFromDomain(cp_model.Domain.FromValues([w for w,*_ in periods]),'franja '+i)
        day[i]=model.NewIntVar(0,2,'día '+i)
        for w,j,lo,hi in periods:
            on=flag(window[i],w)
            model.Add(day[i]==j).OnlyEnforceIf(on)
            model.Add(begin[i]>=j*1440+lo).OnlyEnforceIf(on)
            model.Add(begin[i]<=j*1440+hi-d).OnlyEnforceIf(on)
        variable_site=a.estudio in ('sedes','conjunto') and (w0>=3 or a.movilidad) or (a.estudio=='carga' and i in overload)
        variable_site=variable_site and free_cat
        vs=[v0]
        if variable_site:
            vs=list(S if f11 else MIXED)
            if m['phase']=='final':
                vs=[v for v in vs if v in FINAL]
        venue[i]=model.NewIntVarFromDomain(cp_model.Domain.FromValues([S.index(v) for v in vs]),'sede '+i)
        placement=[]
        for v in vs:
            vi=S.index(v)
            on=flag(venue[i],vi)
            for _,j,_,_ in periods:
                key=(cat,group_line(m,sc),j,v)
                hold=model.NewBoolVar('actividad '+i+v+str(j))
                on_day=flag(day[i],j)
                if j==2 and not a.diagnostico_sin_acto:
                    limits=timing(a.acto,v,a.montaje)
                    model.Add(begin[i]+d<=2880+limits['latest_end']).OnlyEnforceIf([on,on_day])
                model.AddBoolAnd([on,on_day]).OnlyEnforceIf(hold)
                model.AddBoolOr([on.Not(),on_day.Not(),hold])
                activity[key].append(hold)
            for p in ([0] if f11 else [1,2]) if variable_site else [p0]:
                if variable_site:
                    use=model.NewBoolVar(f'{i} {v} {p}')
                    model.AddImplication(use,on)
                    interval=model.NewOptionalFixedSizeIntervalVar(begin[i],occupation[i],use,i)
                else:
                    use=model.NewConstant(1)
                    interval=model.NewFixedSizeIntervalVar(begin[i],occupation[i],i)
                placement.append(use)
                opts[i,v,p]=use
                for lane in (1,2) if not p else (p,):
                    resources[v,lane].append((i,interval))
                if m['phase']=='group' and cat in ('u11','u12') and p!=(1 if m['group_name']=='A' else 2):
                    costs['campo'].append(use)
            if any(teams[t]['name']=='CF Sant Rafel' for t in possible[i]):
                costs['rafel'].append(travel_time(v,'rafel')*on)
        model.AddExactlyOne(placement)
        if 'u11-03' in possible[i]:
            model.Add(begin[i]>=2880+a.cide_hasta).OnlyEnforceIf(flag(window[i],4))
        if m['phase']=='group':
            inner=all(int(m[k+'_team_id'][-2:]) in LOCAL[cat] for k in ('home','away'))
            on27=flag(day[i],0)
            costs['local'].append(on27.Not() if inner else 2*on27)
        drift=model.NewIntVar(0,4200,'diferencia '+i)
        model.AddAbsEquality(drift,begin[i]-t)
        costs['drift'].append(drift)
    for channel in resources.values():
        model.AddNoOverlap([interval for _,interval in channel])
        if a.orden_fijo and a.estudio=='horario':
            for (i,_),(j,_) in zip(sorted(channel,key=lambda z:old[z[0]][0]),sorted(channel,key=lambda z:old[z[0]][0])[1:]):
                model.Add(begin[j]>=begin[i]+occupation[i])
    if a.orden_fijo and a.estudio=='horario':
        seen=set()
        for channel in resources.values():
            order=sorted(channel,key=lambda z:old[z[0]][0])
            for (i,_),(j,_) in zip(order,order[1:]):
                if old[i][0]//1440!=old[j][0]//1440 or (i,j) in seen:
                    continue
                seen.add((i,j))
                target=model.NewBoolVar('diez minutos')
                model.Add(begin[j]>=begin[i]+duration[i]+10).OnlyEnforceIf(target)
                model.Add(begin[j]<begin[i]+duration[i]+10).OnlyEnforceIf(target.Not())
                costs['diez'].append(target.Not())
    if a.optimizar_huecos_fijos:
        assert a.horas_fijas
        positions=defaultdict(list)
        for (i,v,p),use in opts.items():
            for lane in (1,2) if p==0 else (p,):
                positions[v,lane].append((i,use))
        targets=defaultdict(list)
        for (v,lane),matches_here in positions.items():
            matches_here.sort(key=lambda entry:old[entry[0]][0])
            for k,(i,here) in enumerate(matches_here):
                start_i=old[i][0]
                for n in range(k+1,len(matches_here)):
                    j,there=matches_here[n]
                    start_j=old[j][0]
                    if start_j//1440!=start_i//1440:
                        break
                    if start_j<start_i+duration[i]+10:
                        continue
                    missing=[present.Not() for mid,present in matches_here[k+1:n] if start_i<old[mid][0]<start_j]
                    inputs=[here,there,*missing]
                    target=model.NewBoolVar('transición física')
                    model.AddBoolAnd(inputs).OnlyEnforceIf(target)
                    model.AddBoolOr([z.Not() for z in inputs]+[target])
                    targets[v,i,j].append(target)
        for signals in targets.values():
            hit=model.NewBoolVar('transición deduplicada')
            model.AddMaxEquality(hit,signals)
            costs['diez'].append(hit.Not())
    loc={}
    active={}
    for k,bits in activity.items():
        loc[k]=model.NewBoolVar('uso '+str(k))
        model.AddMaxEquality(loc[k],bits)
    for c,l,d in sorted({k[:3] for k in loc}):
        uses=[v for k,v in loc.items() if k[:3]==(c,l,d)]
        active[c,l,d]=model.NewBoolVar('activo '+str((c,l,d)))
        model.AddMaxEquality(active[c,l,d],uses)
        limit=max_sites(c,l,d,sc)
        if d==2 and a.max_sedes_grupo29:
            limit=min(limit,a.max_sedes_grupo29)
        if a.concentracion in ('grupos','categorias'):
            limit=1
        model.Add(sum(uses)<=limit)
        cost=model.NewIntVar(0,5,'sedes adicionales')
        model.Add(cost>=sum(uses)-1)
        costs['sedes'].append(cost)
    if a.concentracion=='categorias' or not a.solo_viabilidad:
        for c in sorted({m['category_id'] for m in matches.values()}):
            for d in range(3):
                uses=[]
                for v in S:
                    bits=[b for (cat,l,day_key,site),b in loc.items() if (cat,day_key,site)==(c,d,v)]
                    if bits:
                        active_site=model.NewBoolVar('categoría '+c+v+str(d))
                        model.AddMaxEquality(active_site,bits)
                        uses.append(active_site)
                if a.concentracion=='categorias':
                    model.Add(sum(uses)<=1)
                else:
                    extra=model.NewIntVar(0,5,'sedes extra de categoría')
                    model.Add(extra>=sum(uses)-1)
                    costs['sedes'].append(extra)
                    divided=model.NewBoolVar('categoría repartida')
                    model.Add(sum(uses)>=2).OnlyEnforceIf(divided)
                    model.Add(sum(uses)<=1).OnlyEnforceIf(divided.Not())
                    costs['sedes'].append(8*divided)
    for (c,l,d,v),val in loc.items():
        for nd in range(d+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                nxt=loc.get((c,nl,nd,v))
                if nxt is not None:
                    middle=[bit for (cat,ln,k),bit in active.items() if cat==c and ln in (l,nl,'X') and d<k<nd]
                    model.AddBoolOr([val.Not(),nxt.Not(),*middle])
    moves={}
    simulated_pairs=defaultdict(int)
    possible_consecutive=set()
    if a.horas_fijas or a.orden_fijo:
        ranks={t:r for group in groups.values() for r,t in enumerate(sorted(group),1)}
        positions={(teams[t]['category_id'],str(r)+teams[t]['group_name']):t for t,r in ranks.items()}
        wins={}
        for m in matches.values():
            if m['phase']=='semifinal':
                wins[positions[m['category_id'],m['home_source']]]=True
                wins[positions[m['category_id'],m['away_source']]]=False
        for t,r,win,ids in trajectories:
            seq=sorted(ids,key=lambda i:old[i][0])
            for i,j in zip(seq,seq[1:]):
                k=tuple(sorted((i,j)))
                possible_consecutive.add(k)
                if r==ranks[t] and win==wins.get(t,True):
                    simulated_pairs[k]+=1
    transport_table=[(i,j,travel_time(v,z)) for i,v in enumerate(S) for j,z in enumerate(S)]
    orders={}
    if a.orden_fijo and a.estudio=='horario':
        for (i,j),n in simulated_pairs.items():
            first,last=sorted((i,j),key=lambda k:old[k][0])
            if old[first][1:3]==old[last][1:3]:
                costs['espera'].append(n*(begin[last]-begin[first]))
    def ordered(i,j):
        k=tuple(sorted((i,j)))
        if k not in orders:
            orders[k]=model.NewBoolVar('orden '+' '.join(k))
        return orders[k] if k[0]==i else orders[k].Not()
    def transit(i,j):
        x=model.NewIntVar(0,45,'viaje '+i+j)
        model.AddAllowedAssignments([venue[i],venue[j],x],transport_table)
        return x
    def connect(i,j,team):
        drive=transit(i,j)
        if team:
            pos=model.NewBoolVar('traslado '+i+j)
            model.Add(drive>0).OnlyEnforceIf(pos)
            model.Add(drive==0).OnlyEnforceIf(pos.Not())
            same=model.NewBoolVar('ambos 29 '+i+j)
            model.AddBoolAnd([flag(day[i],2),flag(day[j],2)]).OnlyEnforceIf(same)
            model.AddBoolOr([flag(day[i],2).Not(),flag(day[j],2).Not(),same])
            moved=model.NewBoolVar('se traslada '+i+j)
            model.AddBoolOr([pos.Not(),same.Not(),moved])
            moves[i,j]=moved
            k=tuple(sorted((i,j)))
            if not (a.horas_fijas or a.orden_fijo) or k in possible_consecutive:
                costs['viajes'].append((1+10*simulated_pairs[k])*moved)
        if before(matches[i],matches[j]) or before(matches[j],matches[i]) or a.orden_fijo or a.horas_fijas:
            if before(matches[j],matches[i]) or (not before(matches[i],matches[j]) and old[i][0]>old[j][0]):
                i,j=j,i
            orderings=[(i,j,None)]
        else:
            order=ordered(i,j)
            orderings=[(i,j,order),(j,i,order.Not())]
        for x,y,z in orderings:
            constraints=[model.Add(begin[y]>=begin[x]+duration[x]+drive+a.calentamiento)]
            if team:
                constraints.append(model.Add(begin[y]>=begin[x]+duration[x]+rests[x]+a.calentamiento))
            if z is not None:
                for cut in constraints:
                    cut.OnlyEnforceIf(z)
    intervals={i:model.NewFixedSizeIntervalVar(begin[i],duration[i]+rests[i]+a.calentamiento,i+' descanso') for i in matches}
    for ids in {tuple(sorted(ids)) for _,_,_,ids in trajectories}:
        model.AddNoOverlap([intervals[i] for i in ids])
    for team in sorted(teams):
        if max(len(ids) for t,_,_,ids in trajectories if t==team)>=7:
            games=[i for i,m in matches.items() if m['phase']=='group' and team in (m['home_team_id'],m['away_team_id'])]
            model.Add(sum(flag(day[i],0) for i in games)>=1)
    if setup['split27']:
        for i,j in sorted(pairs):
            m,n=matches[i],matches[j]
            if m['category_id']==n['category_id']=='infantil' and group_line(m,sc)==group_line(n,sc)=='B':
                model.Add(venue[i]==venue[j]).OnlyEnforceIf([flag(day[i],0),flag(day[j],0)])
    for i,j in sorted(pairs):
        connect(i,j,True)
    protected=['cad-02','u11-02']
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in protected)):
        connect(i,j,False)
    for j,m in matches.items():
        for source in (m['home_source'],m['away_source']):
            if source and ':' not in source:
                for i,g in matches.items():
                    if g['phase']=='group' and g['category_id']==m['category_id'] and g['group_name']==source[-1]:
                        model.Add(begin[j]>=begin[i]+duration[i])
    for t,_,_,ids in trajectories:
        seen=span_support[t]
        ids=tuple(sorted(ids))
        if ids in seen:
            continue
        seen.append(ids)
        for j in range(3):
            model.Add(sum(flag(day[i],j) for i in ids)<=3)
        if a.estudio in ('conjunto','carga') and not a.solo_viabilidad:
            for j in range(3):
                excess=model.NewIntVar(0,6,'exceso '+t)
                model.Add(excess>=sum(flag(day[i],j) for i in ids)-4)
                costs['carga'].append((5 if teams[t]['category_id'] in F11 else 1)*excess)
        if a.prioridad in ('espera','equilibrado') and a.estudio in ('horario','sedes') and not (a.orden_fijo and a.estudio=='horario'):
            for w in range(5):
                games=[begin[i] for i in ids if old[i][1]==w]
                if len(games)>1:
                    start=model.NewIntVar(0,4200,'primero')
                    end=model.NewIntVar(0,4200,'último')
                    model.AddMinEquality(start,games)
                    model.AddMaxEquality(end,games)
                    costs['espera'].append(end-start)
    if a.orden_fijo and a.estudio=='horario':
        for morning,afternoon in ((1,2),(3,4)):
            di,lo,hi=spans[morning]
            for i,j in sorted(pairs):
                if old[j][1]==morning and old[i][1]==afternoon:
                    i,j=j,i
                if old[i][1]!=morning or old[j][1]!=afternoon:
                    continue
                late=model.NewBoolVar('último turno')
                early=model.NewBoolVar('primer turno')
                model.Add(begin[i]+duration[i]>1440*di+hi-rests[i]).OnlyEnforceIf(late)
                model.Add(begin[i]+duration[i]<=1440*di+hi-rests[i]).OnlyEnforceIf(late.Not())
                model.Add(begin[j]<1440*di+spans[afternoon][1]+rests[j]).OnlyEnforceIf(early)
                model.Add(begin[j]>=1440*di+spans[afternoon][1]+rests[j]).OnlyEnforceIf(early.Not())
                penalty=model.NewBoolVar('mediodía')
                model.AddBoolOr([late.Not(),early.Not(),penalty])
                costs['comida'].append(penalty)
    end28=model.NewIntVar(0,4200,'fin día 28')
    ends=[]
    for i,d in duration.items():
        chunk=model.NewIntVar(0,4200,'fin contabilizado día 28')
        on=flag(day[i],1)
        model.Add(chunk==begin[i]+d).OnlyEnforceIf(on)
        model.Add(chunk==0).OnlyEnforceIf(on.Not())
        ends.append(chunk)
    model.AddMaxEquality(end28,ends)
    costs['cierre'].append(end28)
    end=model.NewIntVar(0,4200,'fin torneo')
    model.AddMaxEquality(end,[begin[i]+d for i,d in duration.items()])
    costs['cierre'].append(end)
    weights={'drift':1,'cierre':8,'viajes':35,'carga':500,'espera':3,'local':100,'rafel':4,'campo':6,'sedes':120,'diez':10000000,'comida':100}
    if a.priorizar_comida:
        weights['comida']=10000
    if a.prioridad!='equilibrado':
        weights[a.prioridad]*=100
    if a.solo_huecos:
        model.Minimize(sum(costs['diez']))
    elif not a.solo_viabilidad:
        model.Minimize(sum(weights[k]*sum(v) for k,v in costs.items()))
    if a.solo_viabilidad and a.movilidad==3 and not a.categorias_moviles:
        for (c,g),members in groups.items():
            first=[]
            for team in sorted(members):
                if team in ('cad-02','u11-02','u11-03'):
                    continue
                games=[begin[i] for i,m in matches.items() if m['phase']=='group' and team in (m['home_team_id'],m['away_team_id'])]
                earliest=model.NewIntVar(0,4200,'primer partido '+team)
                model.AddMinEquality(earliest,games)
                first.append(earliest)
            for x,y in zip(first,first[1:]):
                model.Add(x<=y)
    if incident:
        affected=[]
        for i,(t,w,v,p) in old.items():
            if i in incident['locks']:
                model.Add(begin[i]==t)
                model.Add(window[i]==w)
                model.Add(opts[i,v,p]==1)
            for closure in incident['closures']:
                lane=closure.get('pitch')
                if lane in (None,0):
                    hit=flag(venue[i],S.index(closure['site']))
                else:
                    hit=model.NewBoolVar('terreno cerrado')
                    choices=[opts[i,closure['site'],p] for p in (0,lane) if (i,closure['site'],p) in opts]
                    if choices:
                        model.AddMaxEquality(hit,choices)
                    else:
                        model.Add(hit==0)
                after=model.NewBoolVar('después del cierre')
                model.Add(begin[i]>=closure['end']).OnlyEnforceIf([hit,after])
                model.Add(begin[i]+duration[i]+a.calentamiento<=closure['start']).OnlyEnforceIf([hit,after.Not()])
            same_start=flag(begin[i],t)
            same_site=flag(venue[i],S.index(v))
            affected.extend((same_start.Not(),same_site.Not()))
            if (i,v,p) in opts:
                affected.append(opts[i,v,p].Not())
        for t,team in teams.items():
            if team['name']!='CF Sant Rafel':
                continue
            def site_minutes(v):
                return travel_time(v,'rafel')-15 if v!='rafel' else 0
            ranks=[ids for tid,_,_,ids in trajectories if tid==t]
            confirmed={i for i,m in matches.items() if t in (m['home_team_id'],m['away_team_id'])}
            for ids,budget in [(confirmed,sum(site_minutes(old[i][2]) for i in confirmed)),
                               *[(ids,max(sum(site_minutes(old[i][2]) for i in rs) for rs in ranks)) for ids in ranks]]:
                model.Add(sum(site_minutes(v)*flag(venue[i],S.index(v)) for i in ids for v in S)<=budget)
        model.Minimize(100*sum(affected)+sum(costs['drift']))
    for i,(t,w,v,p) in ({} if a.sin_pista else old).items():
        model.AddHint(begin[i],t)
        model.AddHint(window[i],w)
        model.AddHint(venue[i],S.index(v))
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=a.segundos
    solver.parameters.num_search_workers=1
    solver.parameters.random_seed=a.semilla
    solver.parameters.repair_hint=True
    solver.parameters.hint_conflict_limit=10000
    validation=model.Validate()
    if validation:
        raise ValueError(validation)
    status=solver.Solve(model)
    result={'condiciones':asdict(sc),'ajustes':setup,'estado':solver.StatusName(status),
            'segundos':round(solver.WallTime(),2)}
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        result['partidos']={i:[solver.Value(begin[i]),solver.Value(window[i]),v,p] for (i,v,p),slot in opts.items() if solver.Value(slot)}
        assert len(result['partidos'])==146
    a.salida.write_text(json.dumps(result,indent=2))
    print(a.salida,result['estado'],result['segundos'],flush=True)

if __name__=='__main__':
    main()
