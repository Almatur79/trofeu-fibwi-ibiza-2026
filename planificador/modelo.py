"""Domain operations for the isolated interactive calendar."""
import json
import sys
import subprocess
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from itertools import product

ROOT=Path(__file__).resolve().parent.parent
OPT=ROOT/'planificacion'/'candidato'
sys.path.insert(0,str(OPT))

from verificar import verify, save_calendar
from deporte import clock, PHASE
from optimizar import sporting_data, hours, Scenario, block, F11, MIXED, VENUES, FINAL, travel_time, group_line, max_sites

if not __debug__:
    raise RuntimeError('Ejecuta el planificador sin -O para mantener todas las comprobaciones.')

BASE=json.loads((OPT/'resultados'/'solucion.json').read_text())
DATA,MATCHES,TEAMS,GROUPS,PATHS,POSSIBLE,_=sporting_data()
SPANS=hours(Scenario(**BASE['condiciones']),BASE['ajustes'])
LENGTH={i:block(m,BASE['ajustes']) for i,m in MATCHES.items()}
def sporting_stats(book):
    stats=verify(schedule(book))[5]
    for tid,team in TEAMS.items():
        if team['name']!='CF Sant Rafel':
            continue
        def distance(mid):
            v=book[mid][2]
            return travel_time(v,'rafel')-15 if v!='rafel' else 0
        stats['CF Sant Rafel '+tid+' · confirmados']=sum(distance(i) for i,m in MATCHES.items()
           if tid in (m['home_team_id'],m['away_team_id']))
        stats['CF Sant Rafel '+tid+' · peor cruce']=max(sum(distance(i) for i in ids) for t,_,_,ids in PATHS if t==tid)
    return stats
ZONES=[(v,p) for v in VENUES for p in ([0,1,2] if v in MIXED else [0])]
MIDNIGHT=datetime(2026,12,27,tzinfo=ZoneInfo('Europe/Madrid'))

def schedule(book):
    return {**BASE,'partidos':book}

BASE_STATS=sporting_stats(BASE['partidos'])

def field_label(v,p):
    return VENUES[v]+(' · F11' if not p else f' · {p}')

def field_id(v,p):
    return f'{v}-{p}'

def label(m,k,teams=None):
    teams=TEAMS if teams is None else teams
    t=m[f'{k}_team_id']
    if t:
        return teams[t]['name']
    s=m[f'{k}_source']
    if s and s.startswith(('SF:','BR:')):
        return 'Pendiente del mejor segundo'
    if ':' in s:
        kind,i=s.split(':',1)
        return ('Ganador de ' if kind=='W' else 'Perdedor de ')+i
    return s[:-1]+'.º grupo '+s[-1]

def metadata(fixtures=None,teams=None):
    fixtures=MATCHES if fixtures is None else fixtures
    teams=TEAMS if teams is None else teams
    return {'fields':[{'id':field_id(v,p),'label':field_label(v,p),'site':v,'pitch':p} for v,p in ZONES],
            'sites':VENUES,'categories':DATA['categories'],'teams':{i:t['name'] for i,t in teams.items()},'windows':SPANS,
            'matches':{i:{'home':label(m,'home',teams),'away':label(m,'away',teams),'category':m['category_id'],
                          'phase':PHASE[m['phase']],'minutes':block(m,BASE['ajustes']),
                          'regulated':43 if m['category_id'] in F11 else 39} for i,m in fixtures.items()}}

def parse_slot(mid,t,v,p):
    if mid not in MATCHES or type(t) is not int or not 0<=t<4320 or type(v) is not str or type(p) is not int or (v,p) not in ZONES:
        raise ValueError('Horario, partido o campo inválido.')
    candidates=[w for w,(d,lo,hi) in enumerate(SPANS) if d==t//1440 and lo<=t%1440<hi]
    return [t,candidates[0] if candidates else -1,v,p]

def is_closed(v,p,t,end,closure):
    lane=closure.get('pitch')
    return (v==closure['site'] and (lane in (None,0,p) or p==0)
            and t<closure['end'] and end>closure['start'])

def conflict_report(book,closures):
    issues={}
    def add(code,ids,msg,severity='error'):
        ids=tuple(sorted(ids))
        issues.setdefault((code,ids),{'code':code,'matches':ids,'message':msg,'severity':severity})
    lanes=defaultdict(list)
    uses=defaultdict(lambda:defaultdict(set))
    scenario=Scenario(**BASE['condiciones'])
    for i,(t,w,v,p) in book.items():
        m=MATCHES[i]; d=LENGTH[i]
        uses[m['category_id'],group_line(m,scenario),t//1440][v].add(i)
        if w<0 or t%1440+d>SPANS[w][2]:
            add('window',[i],'El partido o su reserva quedan fuera de la franja autorizada.')
        if (p==0)!=(m['category_id'] in F11):
            add('format',[i],'El terreno es incompatible con la modalidad del partido.')
        if m['phase']=='final' and (w!=4 or v not in FINAL):
            add('final',[i],'Las finales deben jugarse el 29 por la tarde en una sede autorizada.')
        if 'u11-03' in POSSIBLE[i] and t//1440==2 and 930<=t%1440<BASE['ajustes']['cide_until']:
            add('cide',[i],'Posible partido del CE Cide en el primer turno de la tarde del 29.')
        for closure in closures:
            if is_closed(v,p,t,t+d+5,closure):
                add('closed',[i],f'El partido coincide con un cierre de {VENUES[v]}.')
        for lane in (1,2) if p==0 else (p,):
            lanes[v,lane].append((t,t+d,i))
        for src in (m['home_source'],m['away_source']):
            if not src:
                continue
            upstream=[src[2:]] if ':' in src else [
                j for j,g in MATCHES.items() if g['phase']=='group' and g['category_id']==m['category_id'] and g['group_name']==src[-1]]
            for j in upstream:
                if book[j][0]+LENGTH[j]>t:
                    add('dependency',[j,i],'La fase de origen aún no ha terminado.')
    for (category,line,day),sites in uses.items():
        if len(sites)>max_sites(category,line,day,scenario):
            add('venue',set().union(*sites.values()),'Una categoría o grupo supera las sedes permitidas para esa jornada.')
        for next_day in range(day+1,3):
            for related in ('A','B','X') if line=='X' else (line,'X'):
                if any(uses.get((category,l,d)) for d in range(day+1,next_day) for l in (line,related,'X')):
                    continue
                other=uses.get((category,related,next_day),{})
                for site in sites.keys() & other.keys():
                    add('rotation',sites[site]|other[site],'La categoría o grupo debe rotar de sede entre jornadas.')
    for timeline in lanes.values():
        ordered=sorted(timeline)
        for n,(t,e,i) in enumerate(ordered):
            for u,_,j in ordered[n+1:]:
                if u>=e+5:
                    break
                add('overlap' if u<e else 'warmup',[i,j],
                    'Terreno ocupado a la vez, incluida la incompatibilidad F11/F7/F8.' if u<e else 'Faltan cinco minutos libres para calentar.')
    for team,_,_,ids in PATHS:
        ordered=sorted(ids,key=lambda i:book[i][0])
        days=Counter(book[i][0]//1440 for i in ordered)
        for day,n in days.items():
            if n>3:
                add('limit',[i for i in ordered if book[i][0]//1440==day],f'{TEAMS[team]["name"]} podría jugar más de tres partidos.')
        for i,j in zip(ordered,ordered[1:]):
            t,w,v,_=book[i]; u,x,z,_=book[j]
            gap=u-t-LENGTH[i]
            turn=50 if TEAMS[team]['category_id'] in F11 else 45
            if gap<turn+5:
                add('rest',[i,j],f'Descanso completo y calentamiento insuficientes para {TEAMS[team]["name"]}.')
            if v!=z and gap<travel_time(v,z)+5:
                add('travel',[i,j],f'Traslado y calentamiento insuficientes para {TEAMS[team]["name"]}.')
            if (w,x) in ((1,2),(3,4)) and t%1440+LENGTH[i]>SPANS[w][2]-turn and u%1440<SPANS[x][1]+turn:
                add('lunch',[i,j],f'{TEAMS[team]["name"]} podría jugar al final de la mañana y al inicio de la tarde.','warning')
    for a,b in product(*(sorted(i for i,t in POSSIBLE.items() if team in t) for team in ('cad-02','u11-02'))):
        i,j=sorted((a,b),key=lambda q:book[q][0])
        t,_,v,_=book[i]; u,_,z,_=book[j]
        if u<t+LENGTH[i]+travel_time(v,z)+5:
            add('genova',[i,j],'Coincidencia o traslado insuficiente entre los dos equipos del CD Génova.')
    if not any(x['severity']=='error' for x in issues.values()):
        try:
            stats=sporting_stats(book)
        except AssertionError:
            add('validation',[], 'La validación completa detecta una restricción de rotación, fase o sede.')
        else:
            for k,original in BASE_STATS.items():
                if k.startswith('CF Sant Rafel ') and stats[k]>original:
                    add('rafel',[], f'Empeora la protección: {k}.')
    return list(issues.values())

def mutate(state,body):
    book={i:list(row) for i,row in state['book'].items()}
    locks=set(state['locks']); closures=list(state['closures'])
    action=body.get('action')
    def require(mid):
        if not isinstance(mid,str) or mid not in book:
            raise ValueError('Partido inválido.')
        if mid in locks:
            raise ValueError('El partido está bloqueado.')
    def move(mid,t,v,p):
        require(mid)
        book[mid]=parse_slot(mid,t,v,p)
    if action=='move':
        move(body.get('match'),body.get('time'),body.get('site'),body.get('pitch'))
    elif action=='swap':
        a,b=body.get('first'),body.get('second')
        require(a);require(b)
        if a==b:
            raise ValueError('Elige dos partidos distintos.')
        book[a],book[b]=book[b],book[a]
    elif action=='shift':
        n=body.get('minutes')
        if type(n) is not int or n==0 or abs(n)>720:
            raise ValueError('El cambio debe ser de 1 a 720 minutos.')
        filters=body.get('filters')
        if not isinstance(filters,dict) or not any(filters.get(k) is not None for k in ('day','site','pitch','category')):
            raise ValueError('Selecciona el alcance del cambio masivo.')
        allowed={'day':(0,1,2),'site':tuple(VENUES),'pitch':(0,1,2),'category':tuple(c['id'] for c in DATA['categories'])}
        if set(filters)-allowed.keys() or any(v is not None and (isinstance(v,bool) or v not in allowed[k]) for k,v in filters.items()):
            raise ValueError('Filtro inválido.')
        moved=0
        for i,(t,w,v,p) in list(book.items()):
            row={'day':t//1440,'site':v,'pitch':p,'category':MATCHES[i]['category_id']}
            if i not in locks and all(filters.get(k) in (None,value) for k,value in row.items()):
                if (t+n)//1440!=t//1440:
                    raise ValueError('El cambio masivo debe permanecer en cada fecha seleccionada.')
                move(i,t+n,v,p); moved+=1
        if not moved:
            raise ValueError('El filtro no contiene partidos desbloqueados.')
    elif action=='lock':
        i=body.get('match')
        if not isinstance(i,str) or i not in book:
            raise ValueError('Partido inválido.')
        locks.symmetric_difference_update([i])
    elif action=='closure':
        v,start,end=body.get('site'),body.get('start'),body.get('end')
        pitch=body.get('pitch')
        if pitch is not None and (not isinstance(v,str) or type(pitch) is not int or (v,pitch) not in ZONES):
            raise ValueError('Campo de cierre inválido.')
        if not isinstance(v,str) or v not in VENUES or type(start) is not int or type(end) is not int or not 0<=start<end<=4320 or (end-1)//1440!=start//1440:
            raise ValueError('Cierre inválido.')
        if len(closures)>=30:
            raise ValueError('Límite de cierres alcanzado.')
        entry={'site':v,'pitch':pitch,'start':start,'end':end}
        if entry not in closures:
            closures.append(entry)
    elif action=='reopen':
        n=body.get('index')
        if type(n) is not int or not 0<=n<len(closures):
            raise ValueError('Cierre inválido.')
        closures.pop(n)
    else:
        raise ValueError('Acción desconocida.')
    return {'book':book,'locks':sorted(locks),'closures':closures}

def solve_weather(state):
    if not state['closures']:
        raise ValueError('Añade primero el cierre meteorológico.')
    affected={i for i,(t,w,v,p) in state['book'].items() if any(
        is_closed(v,p,t,t+LENGTH[i]+5,c) for c in state['closures'])}
    if not affected:
        raise ValueError('Ningún partido coincide con los cierres registrados.')
    if affected.intersection(state['locks']):
        raise ValueError('Un partido bloqueado coincide con el cierre. Desbloquéalo antes de reorganizar.')
    with tempfile.TemporaryDirectory() as name:
        p=Path(name)
        (p/'draft.json').write_text(json.dumps(schedule(state['book'])))
        result={}
        for locks,seconds in ((sorted(set(MATCHES)-affected),3),(state['locks'],8)):
            (p/'constraints.json').write_text(json.dumps({'closures':state['closures'],'locks':locks}))
            cmd=[sys.executable,str(OPT/'optimizar.py'),str(p/'result.json'),'--base',str(p/'draft.json'),
                 '--incidencia',str(p/'constraints.json'),'--diagnostico-sin-acto','--acto','1230','--cierre28','1200',
                 '--cierre29','1110','--calentamiento','5','--estudio','conjunto','--movilidad','3','--segundos',str(seconds)]
            try:
                subprocess.run(cmd,check=True,timeout=seconds+9,capture_output=True)
                result=json.loads((p/'result.json').read_text())
            except (subprocess.SubprocessError,OSError) as exc:
                raise ValueError('El optimizador no terminó. El borrador se conserva.') from exc
            if result.get('partidos'):
                break
    if not result.get('partidos'):
        raise ValueError('No se encontró una propuesta verificable dentro del tiempo de búsqueda. El borrador se conserva.')
    book=result['partidos']
    if any(book[i]!=state['book'][i] for i in state['locks']) or any(x['severity']=='error' for x in conflict_report(book,state['closures'])):
        raise ValueError('La propuesta incumple una protección. El borrador se conserva.')
    return {**state,'book':book}

def rest_rows(table,book):
    if table=='categories':
        return DATA['categories']
    if table=='teams':
        return list(TEAMS.values())
    if table=='venues':
        return [{'id':v,'name':name,'maps_url':'https://www.google.com/maps/search/?api=1&query='+name.replace(' ','+')+'+Ibiza'} for v,name in VENUES.items()]
    if table=='pitches':
        return [{'id':field_id(v,p),'venue_id':v,'name':field_label(v,p),'active':True,'formats':[7,8] if p else [11]} for v,p in ZONES]
    if table=='matches':
        return [{**m,'kickoff_at':(MIDNIGHT+timedelta(minutes=book[i][0])).isoformat() if book else None,
                 'pitch_id':field_id(*book[i][2:]) if book else None,'venue':field_label(*book[i][2:]) if book else None,
                 'status':'scheduled','updated_at':'2026-12-02T00:00:00Z',
                 'home_score':None,'away_score':None,'home_penalties':None,'away_penalties':None,'scoring_mode':'manual'} for i,m in MATCHES.items()]
    return None

def excel(state,path):
    sol=schedule(state['book'])
    info=verify(sol)
    save_calendar(sol,info,path,by_pitch=True)
