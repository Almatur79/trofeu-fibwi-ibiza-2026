"""Verificación de cada propuesta y exportación con nombres reales."""
import argparse
import json
from collections import Counter,defaultdict
from itertools import combinations,product
from pathlib import Path

from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter

from escenarios import Scenario,travel_time,windows
from deporte import PHASE,clock
from deporte import FINAL,LOCAL,VENUES,before,load,paths
from solver import F11,group_line,length,max_sites

def verify(sol):
    data,matches,teams,groups=load()
    sc=Scenario(**sol['condiciones'])
    hrs=windows(sc)
    compact=sol['compacto']
    book=sol['partidos']
    assert len(book)==146 and book.keys()==matches.keys()
    assert len(teams)==51 and len(data['categories'])==6
    d={i:length(m['category_id'],compact) for i,m in matches.items()}
    active=defaultdict(set)
    field=defaultdict(list)
    possible=defaultdict(set)
    prefer=Counter()
    for i,(t,w,v,p) in book.items():
        m=matches[i]
        c=m['category_id']
        di,lo,hi=hrs[w]
        assert t//1440==di and lo<=t%1440 and t%1440+d[i]<=hi
        assert p==0 if c in F11 else p in (1,2) and v not in ('kiko','antoni')
        assert v in VENUES
        if m['phase']=='final':
            assert w==4 and v in FINAL
        active[c,group_line(m,sc),di].add(v)
        for lane in (1,2) if p==0 else (p,):
            field[v,lane].append((t,t+d[i],i))
        if w==0 and m['phase']=='group':
            prefer['Partidos de grupos el 27']+=1
            prefer['27 solo Ibiza y Mallorca']+=all(int(m[f'{side}_team_id'][-2:]) in LOCAL[c] for side in ('home','away'))
        if c in ('u11','u12') and m['phase']=='group':
            prefer['Campo preferido A/B']+=p==(1 if m['group_name']=='A' else 2)
        for side in ('home','away'):
            s=m[f'{side}_source']
            if not s:
                continue
            if ':' in s:
                prev=s[2:]
                assert t>=book[prev][0]+d[prev]
            else:
                assert all(t>=book[j][0]+d[j] for j,a in matches.items()
                           if a['phase']=='group' and a['category_id']==c and a['group_name']==s[-1])
    for timeline in field.values():
        for (_,end,i),(start,_,j) in zip(sorted(timeline),sorted(timeline)[1:]):
            assert start>=end,(i,j)
    for (c,l,di),v in active.items():
        assert len(v)<=max_sites(c,l,di,sc)
        for nd in range(di+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                middle=any(active.get((c,ln,md)) for md in range(di+1,nd) for ln in (l,nl,'X'))
                if not middle:
                    assert not v.intersection(active.get((c,nl,nd),set()))
    routes=defaultdict(list)
    rank_for={team:rank for members in groups.values() for rank,team in enumerate(sorted(members),1)}
    win_for={}
    position={(teams[t]['category_id'],str(r)+teams[t]['group_name']):t for t,r in rank_for.items()}
    for m in matches.values():
        if m['phase']=='semifinal':
            win_for[position[m['category_id'],m['home_source']]]=True
            win_for[position[m['category_id'],m['away_source']]]=False
    example_moves=set()
    all_moves=set()
    lunch=set()
    max_daily=0
    shortest=4320
    scenarios=0
    for team,rank,win,ids in paths(matches,teams,groups):
        scenarios+=1
        ordered=sorted(ids,key=lambda i:book[i][0])
        max_daily=max(max_daily,max(Counter(book[i][0]//1440 for i in ordered).values()))
        for i in ordered:
            possible[i].add(team)
            if team=='u11-03':
                assert book[i][0]!=2*1440+930
        route=set()
        c=teams[team]['category_id']
        rest=length(c,False) if sol.get('descanso_referencia') else length(c,compact)
        for i,j in zip(ordered,ordered[1:]):
            ti,wi,vi,_=book[i]
            tj,wj,vj,_=book[j]
            gap=tj-ti-d[i]
            assert gap>=rest and not before(matches[j],matches[i])
            shortest=min(shortest,gap)
            if ti//1440==tj//1440 and vi!=vj:
                assert gap>=travel_time(vi,vj)
                route.add((team,i,j))
            if (wi,wj) in ((1,2),(3,4)) and ti%1440>=hrs[wi][2]-2*d[i]+1 and tj%1440<hrs[wj][1]+d[j]:
                lunch.add((team,i,j))
        if rank==rank_for[team] and win==win_for.get(team,True):
            example_moves.update(route)
        routes[team].append(route)
        all_moves.update(route)
    conflicts=[]
    genova=[t for t in teams if teams[t]['name']=='CD Génova']
    genova_pairs=0
    genova_min=4320
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in genova)):
        a,b=sorted((i,j),key=lambda k:book[k][0])
        x,_,v,_=book[a]
        y,_,z,_=book[b]
        gap=y-x-d[a]
        req=travel_time(v,z)
        genova_pairs+=1
        if v!=z and x//1440==y//1440:
            genova_min=min(genova_min,gap)
        if gap<req:
            assert not sc.genova
            conflicts.append((a,b,gap,req))
    counts=dict(prefer)
    counts.update({'Trayectorias':scenarios,'Partidos por equipo en un día (máximo observado)':max_daily,
        'Tiempo libre mínimo entre partidos (min)':shortest,'Pares posibles último/primer turno':len(lunch),
        'Traslados seguros en todas las trayectorias (cota inferior)':sum(min(map(len,r)) for r in routes.values()),
        'Traslados por equipo sumados (cota superior)':sum(max(map(len,r)) for r in routes.values()),
        'Traslados posibles distintos (equipo y partidos)':len(all_moves),
        'Traslados en una clasificación simulada coherente':len(example_moves),
        'Pares CD Génova comprobados':genova_pairs,'Conflictos CD Génova':len(conflicts),
        'Solapamientos CD Génova':sum(gap<0 for _,_,gap,_ in conflicts)})
    if genova_min<4320:
        counts['Margen CD Génova entre sedes en un mismo día (min)']=genova_min
    for di in (1,2):
        before_lunch=[t%1440+d[i] for i,(t,w,v,p) in book.items() if w==2*di-1]
        after_lunch=[t%1440 for t,w,v,p in book.values() if w==2*di]
        if before_lunch and after_lunch:
            counts[f'Pausa común global {27+di} diciembre (min)']=min(after_lunch)-max(before_lunch)
    return data,matches,teams,possible,counts,all_moves,conflicts,lunch

def export(sol,code,dest):
    data,matches,teams,possible,counts,moves,conflicts,lunch=verify(sol)
    names={c['id']:c['name'] for c in data['categories']}
    book=sol['partidos']
    wb=Workbook()
    summary=wb.active
    summary.title='Validación'
    summary.append(['Control','Resultado'])
    summary.append(['Escenario',code])
    summary.append(['Simulación','Para estudio. Pendiente de decisión de la organización.'])
    summary.append(['Configuración',json.dumps(sol['condiciones'],ensure_ascii=False)])
    for item in counts.items():
        summary.append(item)
    def side(m,k):
        if t:=m[k+'_team_id']:
            return teams[t]['name']
        src=m[k+'_source']
        if ':' in src:
            result,pred=src.split(':',1)
            return ('Ganador de ' if result=='W' else 'Perdedor de ')+pred
        return src[:-1]+'.º grupo '+src[-1]
    cols=['Fecha','Inicio Ibiza','Fin reglamentario','Fin de franja','Instalación','Campo','Categoría','Fase','Grupo','Local u origen','Visitante u origen','ID']
    rows=[]
    for i,(t,w,v,p) in book.items():
        m=matches[i]
        c=m['category_id']
        rows.append([f'{27+t//1440}/12/2026',clock(t),clock(t+(39 if p else 43)),clock(t+length(c,sol['compacto'])),VENUES[v],
                     'F11' if not p else str(p),names[c],PHASE[m['phase']],m['group_name'],side(m,'home'),side(m,'away'),i])
    rows.sort()
    team_rows=[]
    for row in rows:
        i=row[-1]
        m=matches[i]
        for t in sorted(possible[i]):
            confirmed=t in (m['home_team_id'],m['away_team_id'])
            team_rows.append([teams[t]['name'],t,'Confirmada' if confirmed else 'Según clasificación y resultado',*row])
    for title,view,header in (
        ('Calendario',rows,cols),('Por instalación',sorted(rows,key=lambda a:(a[4],a[0],a[1])),cols),
        ('Por categoría',sorted(rows,key=lambda a:(a[6],a[0],a[1])),cols),
        ('Por equipo',sorted(team_rows,key=lambda a:(a[1],a[3],a[4])),['Equipo','ID equipo','Participación',*cols])):
        ws=wb.create_sheet(title)
        ws.append(header)
        for row in view:
            ws.append(row)
    for title,rows_ in (('Traslados posibles',moves),('Pausa de mediodía',lunch)):
        ws=wb.create_sheet(title)
        ws.append(['Equipo','Categoría','Fecha','Partido previo','Sede previa','Partido posterior','Sede posterior','Margen min','Traslado y citación min'])
        for t,i,j in sorted(rows_):
            a,_,v,_=book[i]
            b,_,z,_=book[j]
            ws.append([teams[t]['name'],names[teams[t]['category_id']],f'{27+a//1440}/12/2026',i,VENUES[v],j,VENUES[z],
                       b-a-length(matches[i]['category_id'],sol['compacto']),travel_time(v,z)])
    if conflicts:
        ws=wb.create_sheet('Conflictos CD Génova')
        ws.append(['Partido anterior','Partido posterior','Margen min','Margen necesario min'])
        for row in conflicts:
            ws.append(row)
    for ws in wb:
        ws.freeze_panes='A2'
        if ws!=summary:
            ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:
            cell.font=Font(color='FFFFFF',bold=True)
            cell.fill=PatternFill('solid',fgColor='192B52')
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width=min(105,2+max(len(str(c.value or '')) for c in col))
    target=dest/f'{code}-calendario.xlsx'
    wb.save(target)
    check=load_workbook(target,read_only=True)
    assert len(list(check['Calendario'].values))==147
    check.close()
    (dest/f'{code}-validacion.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2))
    print(code,counts,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('codigo')
    p.add_argument('solucion',type=Path)
    p.add_argument('destino',type=Path)
    a=p.parse_args()
    a.destino.mkdir(parents=True,exist_ok=True)
    export(json.loads(a.solucion.read_text()),a.codigo,a.destino)
