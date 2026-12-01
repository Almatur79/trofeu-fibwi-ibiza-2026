"""Verifica una solución y genera las vistas para la organización."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from planificar import FINAL, LOCAL, TRAVEL, VENUES, WINDOWS, before, duration, line, load, paths

PHASE = {'group':'Grupos','semifinal':'Semifinal','final':'Final','third_place':'Tercer puesto','consolation':'Consolación'}

def clock(minutes):
    hour, minute = divmod(minutes % 1440,60)
    return f'{hour:02}:{minute:02}'

def check(solution):
    data,matches,teams,groups=load()
    entries=solution['partidos']
    compact=solution['compacto']
    assert len(entries)==len(matches)==146 and entries.keys()==matches.keys()
    assert len(teams)==51 and len(data['categories'])==6
    scenarios=list(paths(matches,teams,groups))
    activity=defaultdict(set)
    possible=defaultdict(set)
    pitches=defaultdict(list)
    counts=Counter()
    for mid,(t,w,v,p) in entries.items():
        m=matches[mid]
        c=m['category_id']
        di,lo,hi=WINDOWS[w]
        d=duration(c,compact)
        assert t//1440==di and lo<=t%1440 and t%1440+d<=hi
        assert p in ((0,) if c in ('cadete','infantil') else (1,2))
        assert not p or v not in ('kiko','antoni')
        assert v in VENUES
        if m['phase']=='final':
            assert w==4 and v in FINAL
        for lane in (1,2) if not p else (p,):
            pitches[v,lane].append((t,t+d))
        activity[c,line(m),di].add(v)
        if w==0 and m['phase']=='group':
            counts['Partidos día 27 íntegramente Ibiza/Mallorca']+=all(int(m[s+'_team_id'][-2:]) in LOCAL[c] for s in ('home','away'))
        if m['phase']=='group' and c in ('u11','u12'):
            counts['Grupos F7 en campo preferido']+=p==(1 if m['group_name']=='A' else 2)
        for src in (m['home_source'],m['away_source']):
            if not src or ':' in src:
                continue
            assert all(t>=entries[a['id']][0]+d for a in matches.values()
                       if a['category_id']==c and a['phase']=='group' and a['group_name']==src[-1])
    for timeline in pitches.values():
        for (_,end),(start,_) in zip(sorted(timeline),sorted(timeline)[1:]):
            assert start>=end
    for (c,l,di),v in activity.items():
        assert len(v)==1
        for nd in range(di+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                if not any(activity.get((c,ln,md)) for md in range(di+1,nd) for ln in (l,nl,'X')):
                    assert not v.intersection(activity.get((c,nl,nd),set()))
    moves=set()
    lunch=set()
    min_games=146
    min_rest=4320
    for team,rank,win,ids in scenarios:
        min_games=min(min_games,len(ids))
        d=duration(teams[team]['category_id'],compact)
        for mid in ids:
            possible[mid].add(team)
            if team=='u11-03':
                assert entries[mid][0]!=2*1440+930
        for i,j in combinations(sorted(ids,key=lambda i:entries[i][0]),2):
            a,b=matches[i],matches[j]
            ti,wi,vi,_=entries[i]
            tj,wj,vj,_=entries[j]
            assert tj-ti>=2*d and not before(b,a)
            min_rest=min(min_rest,tj-ti-d)
            if ti//1440==tj//1440 and vi!=vj:
                moves.add((team,i,j))
            if (wi,wj) in ((1,2),(3,4)):
                _,lo,hi=WINDOWS[wi]
                if ti%1440>=hi-2*d+1 and tj%1440<WINDOWS[wj][1]+d:
                    lunch.add((team,i,j))
    genova=[t for t in teams if teams[t]['name']=='CD Génova']
    comparisons=0
    min_travel=4320
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in genova)):
        a,b=sorted((i,j),key=lambda k:entries[k][0])
        x,_,v,_=entries[a]
        y,_,z,_=entries[b]
        rest=y-x-duration(matches[a]['category_id'],compact)
        assert rest>= (TRAVEL if v!=z else 0)
        if v!=z and x//1440==y//1440:
            min_travel=min(min_travel,rest)
        comparisons+=1
    counts.update({'Posibles trayectorias verificadas':len(scenarios),'Combinaciones entre partidos de CD Génova':comparisons,
        'Mínimo de partidos por equipo':min_games,'Mínimo libre entre franjas (min)':min_rest,
        'Posibles pares con traslado intrajornada':len(moves),'Posibles pares de último/primer turno':len(lunch)})
    if min_travel<4320:
        counts['Margen mínimo intersede CD Génova en el mismo día (min)']=min_travel
    for m in matches.values():
        if m['phase'] in ('semifinal','final','third_place','consolation'):
            for s in ('home_source','away_source'):
                if m[s] and ':' in m[s]:
                    pred=m[s].split(':',1)[1]
                    assert entries[m['id']][0]>=entries[pred][0]+2*duration(m['category_id'],compact)
    return data,matches,teams,possible,counts,moves,lunch

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('solucion',type=Path)
    parser.add_argument('destino',type=Path)
    args=parser.parse_args()
    args.destino.mkdir(parents=True,exist_ok=True)
    solution=json.loads(args.solucion.read_text())
    data,matches,teams,possible,counts,moves,lunch=check(solution)
    categories={c['id']:c['name'] for c in data['categories']}
    workbook=Workbook()
    summary=workbook.active
    summary.title='Validación'
    summary.append(['Control','Resultado'])
    for item in counts.items():
        summary.append(item)
    tab_names=['Todos','Por instalación','Por equipo','Por categoría']
    headers=['Fecha','Inicio Ibiza','Fin de juego reglamentario','Fin de franja','Instalación','Campo','Categoría','Fase','Grupo','Local u origen','Visitante u origen','ID']
    rows=[]
    def side(m,k):
        team=m[k+'_team_id']
        if team:
            return teams[team]['name']
        src=m[k+'_source']
        if ':' in src:
            result,pred=src.split(':',1)
            return ('Ganador' if result=='W' else 'Perdedor')+' de '+pred
        return src[:-1]+'.º grupo '+src[-1]
    for mid,(t,w,v,p) in solution['partidos'].items():
        m=matches[mid]
        c=m['category_id']
        rows.append([f'{27+t//1440:02}/12/2026',clock(t),clock(t+(39 if p else 43)),clock(t+duration(c,solution['compacto'])),
            VENUES[v],'F11' if not p else str(p),categories[c],PHASE[m['phase']],m['group_name'] or '',side(m,'home'),side(m,'away'),mid])
    rows.sort()
    team_rows=[]
    for row in rows:
        mid=row[-1]
        m=matches[mid]
        for team in sorted(possible[mid]):
            team_rows.append([teams[team]['name'],team,'Confirmado' if team in (m['home_team_id'],m['away_team_id']) else 'Según clasificación y resultado',*row])
    views=[rows,sorted(rows,key=lambda a:(a[4],a[0],a[1],a[5])),
        sorted(team_rows,key=lambda a:(a[1],a[3],a[4])),sorted(rows,key=lambda a:(a[6],a[0],a[1]))]
    for title,view in zip(tab_names,views):
        ws=workbook.create_sheet(title)
        columns=(['Equipo','Código de equipo','Participación']+headers) if title=='Por equipo' else headers
        ws.append(columns)
        for row in view:
            ws.append(row)
        with (args.destino/(title.lower().replace(' ','_')+'.csv')).open('w',encoding='utf-8-sig',newline='') as handle:
            writer=csv.writer(handle,delimiter=';')
            writer.writerow(columns)
            writer.writerows(view)
    report=[
        '# Validación del calendario del Trofeu fibwi Ibiza 2026',
        '',
        'Propuesta interna para revisión. Horarios en hora local de Ibiza.',
        '',
        '## Reglas obligatorias verificadas',
        '',
        '- 146 partidos, 51 equipos y 6 categorías de la foto de Supabase.',
        '- Inicio y fin de franja dentro de cada ventana autorizada.',
        '- Formato por campo y exclusión simultánea F11 frente a F7/F8 en las cuatro instalaciones mixtas.',
        '- Sede diaria única por categoría. Infantil y Cadete pueden separar los grupos y tienen sede común para eliminatorias.',
        '- Rotación entre jornadas con actividad para la categoría o grupo.',
        '- Descanso de un turno completo para cualquier participante posible.',
        '- CD Génova sin coincidencias y margen intersede de 45 minutos, compuesto por 30 de trayecto y 15 de citación. El tiempo real por carretera requiere confirmación operativa.',
        '- Las seis finales el 29 por la tarde en Es Putxet, Sant Antoni o Sant Josep.',
        '- CE Cide sin partido posible a las 15:30 del 29.',
        '- Cierre de los grupos de origen y finalización de las semifinales antes de sus partidos dependientes.',
        '',
        '## Preferencias y controles cuantitativos',
        '',
        *[f'- {k} — {v}' for k,v in counts.items()],
        '',
        '### Posibles desplazamientos durante una jornada',
        '',
        *[f'- {teams[t]["name"]} ({t}) — {i} / {j}' for t,i,j in sorted(moves)],
        '',
        '### Posibles partidos en el último turno de mañana y el primero de tarde',
        '',
        *[f'- {teams[t]["name"]} ({t}) — {i} / {j}' for t,i,j in sorted(lunch)],
    ]
    (args.destino/'validacion.md').write_text('\n'.join(report)+'\n')
    for ws in workbook:
        ws.freeze_panes='A2'
        ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:
            cell.font=Font(color='FFFFFF',bold=True)
            cell.fill=PatternFill('solid',fgColor='192B52')
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width=min(65,2+max(len(str(c.value or '')) for c in col))
    target=args.destino/'Trofeu-Ibiza-2026.xlsx'
    workbook.save(target)
    validated=load_workbook(target,read_only=True)
    assert all(validated[name].max_row==147 for name in ('Todos','Por instalación','Por categoría'))
    assert validated['Por equipo'].max_row==len(team_rows)+1
    print(dict(counts))

if __name__=='__main__':
    main()
