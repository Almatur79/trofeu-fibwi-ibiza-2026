"""Auditoría de llegada tras cada último partido posible."""
from collections import Counter, defaultdict

from optimizar import sporting_data, block
from logistica import timing

def examine(sol,ceremony):
    _,matches,teams,_,paths,_,_=sporting_data()
    book=sol['partidos']
    setup=sol['ajustes']
    results=set()
    heavy=set()
    peak=0
    late=set()
    setup_matches=[]
    arrivals=defaultdict(set)
    last_field=None
    for i,(t,w,v,p) in book.items():
        end=t%1440+block(matches[i],setup)
        if w in (3,4) and v=='rafel':
            last_field=max(last_field or 0,end)
            if end>timing(ceremony,v,setup.get('setup_minutes',120))['setup']-15:
                setup_matches.append(i)
    for team,rank,win,ids in paths:
        daily=Counter(book[i][0]//1440 for i in ids)
        peak=max(peak,max(daily.values()))
        heavy.update((team,di+27) for di,n in daily.items() if n>3)
        today=[i for i in ids if book[i][1] in (3,4)]
        if not today:
            arrivals[team].add(('','hotel',None,None,None))
            continue
        i=max(today,key=lambda k:book[k][0])
        t,w,v,p=book[i]
        end=t%1440+block(matches[i],setup)
        rule=timing(ceremony,v,setup.get("setup_minutes",120))
        arrival=end+rule['readiness']+rule['to_site']
        gap=ceremony-rule['checkin']-arrival
        if gap<0:
            late.add((team,i))
        arrivals[team].add((i,v,end,arrival,gap))
    for team,arr in arrivals.items():
        for i,v,end,arrival,gap in arr:
            results.add((team,teams[team]['name'],teams[team]['category_id'],i,v,end,arrival,gap))
    return {'carga_max':peak,'carga_incumple':len(heavy),'llegadas_incumplen':len(late),
            'montaje_incumple':len(setup_matches),'ultimo_fin_rafel':last_field,
            'llegada_mas_tardia':max((r[-2] for r in results if r[-2] is not None),default=None)},results
