"""Oráculo a partir del inventario y reglas escritas, sin importar la aplicación."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations, product
import json
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT/'planificacion/estudio/datos.json').read_text())
CANDIDATE = json.loads((ROOT/'planificacion/candidato/resultados/solucion.json').read_text())
FIXTURES = {m['id']: m for m in DATA['matches']}
TEAMS = {t['id']: t for t in DATA['teams']}
GROUPS = defaultdict(list)
for key,t in TEAMS.items():
    GROUPS[t['category_id'],t['group_name']].append(key)
BIG = {'infantil','cadete'}
SMALL_SITES = {'putxet','rafel','josep','canto'}
SITES = SMALL_SITES | {'kiko','antoni'}
WINDOWS = [(0,870,1080),(1,540,810),(1,930,1200),(2,540,810),(2,930,1110)]
ROAD = {
    'putxet':{'josep':25,'rafel':20,'canto':15,'antoni':30,'kiko':20},
    'josep':{'rafel':25,'canto':25,'antoni':25,'kiko':20},
    'rafel':{'canto':20,'antoni':20,'kiko':25},
    'canto':{'antoni':30,'kiko':20},
    'antoni':{'kiko':30},
}


def route(a,b):
    if a==b:
        return 0
    return (ROAD.get(a,{}).get(b) or ROAD[b][a])+15


def fixture_rules(m):
    large=m['category_id'] in BIG
    regular=43 if large else 39
    turn=50 if large else 45
    reserve={'group':0,'final':12}.get(m['phase'],8)
    return max(regular+reserve,turn),turn


def graph():
    edges=defaultdict(set)
    origins=defaultdict(set)
    for k,m in FIXTURES.items():
        for side in ('home','away'):
            s=m[side+'_source']
            if s and ':' in s:
                edge,prev=s.split(':',1)
                assert prev in FIXTURES and FIXTURES[prev]['category_id']==m['category_id']
                edges[prev,edge].add(k)
            elif s:
                rank=int(s[:-1])
                assert 1<=rank<=len(GROUPS[m['category_id'],s[-1]])
                origins[m['category_id'],s].add(k)
    return edges,origins


def paths():
    edges,origins=graph()
    def descend(fixtures,seen=frozenset()):
        if seen.intersection(fixtures):
            raise AssertionError('Ciclo en el cuadro deportivo')
        if not fixtures:
            return [seen]
        return [out for branches in product(*(set(map(frozenset,(edges[k,'W'],edges[k,'L']))) for k in fixtures))
                for out in descend(set().union(*branches),seen|fixtures)]
    for tid,t in TEAMS.items():
        c,g=t['category_id'],t['group_name']
        confirmed=frozenset(k for k,m in FIXTURES.items() if tid in (m['home_team_id'],m['away_team_id']))
        for number in range(1,len(GROUPS[c,g])+1):
            for branch in descend(origins[c,f'{number}{g}']):
                yield tid,number,confirmed|branch


def schedule_errors(book):
    errors=set()
    if set(book)!=set(FIXTURES):
        return {'inventario'}
    possible=defaultdict(set)
    grounds=defaultdict(set)
    for mid,(start,slot,venue,pitch) in book.items():
        m=FIXTURES[mid]
        category=m['category_id']
        elapsed,_=fixture_rules(m)
        if not 0<=slot<len(WINDOWS):
            errors.add('franja')
            continue
        d,low,high=WINDOWS[slot]
        if start//1440!=d or start%1440<low or start%1440+elapsed>high:
            errors.add('franja')
        if venue not in SITES or (category in BIG and pitch!=0) or (category not in BIG and (venue not in SMALL_SITES or pitch not in (1,2))):
            errors.add('formato')
        if m['phase']=='final' and (slot!=4 or venue not in {'putxet','antoni','josep'}):
            errors.add('final')
        line=m['group_name'] if m['phase']=='group' and category in BIG|{'u11'} else 'X'
        grounds[category,line,d].add(venue)
        for source in (m['home_source'],m['away_source']):
            if not source:
                continue
            if ':' in source:
                prior=[source.split(':',1)[1]]
            else:
                prior=[j for j,n in FIXTURES.items() if n['phase']=='group' and
                       n['category_id']==category and n['group_name']==source[-1]]
            if any(book[j][0]+fixture_rules(FIXTURES[j])[0]>start for j in prior):
                errors.add('dependencia')
    for (a,x),(b,y) in combinations(book.items(),2):
        t,_,v,p=x
        u,_,z,q=y
        if v==z and (not p or not q or p==q):
            first,second,mid=(t,u,a) if t<=u else (u,t,b)
            if second-first<fixture_rules(FIXTURES[mid])[0]+5:
                errors.add('calentamiento o simultaneidad')
    for (category,line,day),sites in grounds.items():
        if day<2 and len(sites)>1:
            errors.add('concentración')
        for following in range(day+1,3):
            for other in ('A','B','X') if line=='X' else (line,'X'):
                if not any((category,k,d) in grounds for d in range(day+1,following) for k in (line,other,'X')):
                    if sites & grounds.get((category,other,following),set()):
                        errors.add('rotación')
    for team,_,trajectory in paths():
        order=sorted(trajectory,key=lambda x:book[x][0])
        if max(Counter(book[k][0]//1440 for k in order).values())>3:
            errors.add('carga diaria')
        for k in order:
            possible[k].add(team)
        for a,b in zip(order,order[1:]):
            t,_,v,_=book[a]
            u,_,z,_=book[b]
            elapsed,rest=fixture_rules(FIXTURES[a])
            if u-t-elapsed<rest+5:
                errors.add('descanso')
            if v!=z and t//1440==u//1440 and u-t-elapsed<route(v,z)+5:
                errors.add('traslado')
    if any(w==4 and t%1440<975 and 'u11-03' in possible[i] for i,(t,w,_,_) in book.items()):
        errors.add('CE Cide')
    g=[[i for i in book if club in possible[i]] for club in ('cad-02','u11-02')]
    for a,b in product(*g):
        early,late=sorted((a,b),key=lambda x:book[x][0])
        t,_,v,_=book[early]
        u,_,z,_=book[late]
        if u-t<fixture_rules(FIXTURES[early])[0]+route(v,z)+5:
            errors.add('CD Génova')
    return errors


def timestamp(local_minute):
    day,minute=divmod(local_minute,1440)
    local=datetime(2026,12,27+day,tzinfo=ZoneInfo('Europe/Madrid'))+timedelta(minutes=minute)
    return local.astimezone(timezone.utc)


def rankings(group,record,*,fixtures=FIXTURES,groups=GROUPS):
    members=groups[group]
    table={member:[] for member in members}
    for k,(local,away,local_fp,away_fp) in record.items():
        m=fixtures[k]
        if m['phase']!='group' or (m['category_id'],m['group_name'])!=group:
            continue
        a,b=m['home_team_id'],m['away_team_id']
        for who,opponent,x,y,fair in [(a,b,local,away,local_fp),(b,a,away,local,away_fp)]:
            # Remove the excess from the winning side before calculating the adjusted table.
            if x>y+9:
                x=y+9
            if y>x+9:
                y=x+9
            table[who].append((opponent,x,y,fair))
    def total(member,allowed):
        games=[(x,y,p) for opponent,x,y,p in table[member] if opponent in allowed]
        return (sum(3 if x>y else int(x==y) for x,y,_ in games),sum(x-y for x,y,_ in games),
                sum(y for _,y,_ in games),sum(p for _,_,p in games),len(games))
    overall={team:total(team,members) for team in members}
    ranked=[]
    for points in sorted({v[0] for v in overall.values()},reverse=True):
        tier={team for team in members if overall[team][0]==points}
        ties={}
        for team in tier:
            _,diff,against,fair,_=overall[team]
            mini=total(team,tier)
            key=(diff,mini[0],-fair,-against) if len(tier)==2 else (mini[0],mini[1],-fair,-mini[2])
            ties.setdefault(key,set()).add(team)
        ranked.extend(ties[k] for k in sorted(ties,reverse=True))
    return ranked,overall
