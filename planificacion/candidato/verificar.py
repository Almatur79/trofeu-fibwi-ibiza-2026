"""Verifica los calendarios y exporta la comparación y las agendas protegidas."""
import argparse
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from optimizar import block,hours,sporting_data,Scenario,FINAL,LOCAL,MIXED,VENUES,travel_time,F11,group_line,max_sites,before
from deporte import PHASE,clock

G_SETUP={'turns':[42,44],'penalties':0,'close28':1140,'close29':1140}

def read(file):
    sol=json.loads(file.read_text())
    sol.setdefault('ajustes',G_SETUP)
    return sol

def verify(sol):
    data,matches,teams,groups,paths,possible,_=sporting_data()
    book=sol['partidos']
    assert len(book)==146 and book.keys()==matches.keys() and len(teams)==51 and len(data['categories'])==6
    setup=sol['ajustes']
    scenario=Scenario(**sol['condiciones'])
    assert scenario.genova
    spans=hours(scenario,setup)
    use=defaultdict(list)
    sites=defaultdict(set)
    d={i:block(m,setup) for i,m in matches.items()}
    rests={i:setup['turns'][int(m['category_id'] in F11)] for i,m in matches.items()}
    values={}
    warm=setup.get('warmup',0)
    earliest=defaultdict(set)
    cadence=defaultdict(list)
    local=[]
    rafel=[]
    for i,(t,w,v,p) in book.items():
        m=matches[i]
        cat=m['category_id']
        di,lo,hi=spans[w]
        assert t//1440==di and lo<=t%1440 and t%1440+d[i]<=hi
        assert p==0 if cat in F11 else v in MIXED and p in (1,2)
        assert v in VENUES
        if m['phase']=='final':
            assert w==4 and v in FINAL
        if 'u11-03' in possible[i]:
            assert w!=4 or t%1440>=setup.get('cide_until',931)
        for lane in (1,2) if p==0 else (p,):
            guard_end=t+d[i]
            if setup.get('use_group_margin') and m['phase']=='group':
                guard_end=t+max(d[i]-warm,43 if cat in F11 else 39)
            use[v,lane].append((t,guard_end))
        sites[cat,group_line(m,scenario),di].add(v)
        cadence[w].append((t,t+d[i]))
        for side in ('home','away'):
            s=m[f'{side}_source']
            if not s:
                continue
            if ':' in s:
                prev=s[2:]
                assert t>=book[prev][0]+d[prev]+rests[prev]
            else:
                assert all(t>=book[j][0]+d[j] for j,a in matches.items() if a['phase']=='group' and a['category_id']==cat and a['group_name']==s[-1])
        if di==0 and m['phase']=='group':
            for k in ('home','away'):
                earliest[m[k+'_team_id']].add(v)
            local.append(all(int(m[k+'_team_id'][-2:]) in LOCAL[cat] for k in ('home','away')))
        if any(teams[k]['name']=='CF Sant Rafel' for k in possible[i]):
            rafel.append(travel_time(v,'rafel')-15 if v!='rafel' else 0)
    for timeline in use.values():
        for (_,end),(start,_) in zip(sorted(timeline),sorted(timeline)[1:]):
            assert start>=end+warm
    for (c,l,di),v in sites.items():
        exception=setup.get('split27',False) and (c,l,di)==('infantil','B',0)
        if exception:
            assert len(v)==2
            assert sum(w==0 and matches[i]['category_id']=='infantil' and matches[i]['group_name']=='B' for i,(t,w,v,p) in book.items())==3
            assert all(len(venues)<=1 for venues in earliest.values())
        else:
            assert len(v)<=max_sites(c,l,di,scenario)
        for nd in range(di+1,3):
            for nl in ('A','B','X') if l=='X' else (l,'X'):
                middle=any(sites.get((c,ln,md)) for md in range(di+1,nd) for ln in (l,nl,'X'))
                if not middle:
                    assert not v.intersection(sites.get((c,nl,nd),set()))
    category_sites=defaultdict(set)
    for (c,l,di),v in sites.items():
        category_sites[c,di].update(v)
    mode=setup.get('concentration','flexible')
    if mode in ('grupos','categorias'):
        assert max(map(len,sites.values()))==1
    if setup.get('max_group_sites29'):
        assert max(len(v) for (c,l,di),v in sites.items() if di==2)<=setup['max_group_sites29']
    if mode=='categorias':
        assert max(map(len,category_sites.values()))==1
    values['Categorías-día en una sola sede']=sum(len(s)==1 for s in category_sites.values())
    values['Categorías-día con competición']=len(category_sites)
    values['Repartos adicionales el 29 por grupo o fase']=sum(len(v)-1 for (c,l,di),v in sites.items() if di==2)
    values['Rotación diaria']='Verificada'
    position={(teams[t]['category_id'],str(r)+teams[t]['group_name']):t for group in groups.values() for r,t in enumerate(sorted(group),1)}
    ranking={t:r for group in groups.values() for r,t in enumerate(sorted(group),1)}
    wins={}
    for m in matches.values():
        if m['phase']=='semifinal':
            wins[position[m['category_id'],m['home_source']]]=True
            wins[position[m['category_id'],m['away_source']]]=False
    moves=defaultdict(list)
    waits=[]
    sample_moves=0
    peak={}
    min_rest=4200
    daily=set()
    for team,rank,win,ids in paths:
        ordered=sorted(ids,key=lambda i:book[i][0])
        days=Counter(book[i][0]//1440 for i in ids)
        if 'daily_cap' in setup:
            assert max(days.values())<=setup['daily_cap']
        peak[team]=max(peak.get(team,0),max(days.values()))
        movement=0
        extra=0
        for i,j in zip(ordered,ordered[1:]):
            t,w,v,_=book[i]
            u,x,z,_=book[j]
            gap=u-t-d[i]
            assert gap>=rests[i]+warm and not before(matches[j],matches[i])
            min_rest=min(min_rest,gap)
            if t//1440==u//1440 and v!=z:
                assert gap>=travel_time(v,z)+warm
                if t//1440==2:
                    movement+=1
            if w==x and v==z:
                extra+=gap-rests[i]-warm
        moves[team].append(movement)
        if rank==ranking[team] and win==wins.get(team,True):
            sample_moves+=movement
            waits.append(extra)
        for day,n in days.items():
            if n>4:
                daily.add((team,day))
    margins=[]
    links=0
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in ('cad-02','u11-02'))):
        first,second=sorted((i,j),key=lambda k:book[k][0])
        t,_,v,_=book[first]
        u,_,z,_=book[second]
        gap=u-t-d[first]
        assert gap>=travel_time(v,z)+warm
        if t//1440==u//1440 and v!=z:
            margins.append(gap)
        links+=1
    values.update({
        'Último fin día 28':clock(max(end for w in (1,2) for _,end in cadence[w])),
        'Último fin día 29':clock(max(end for w in (3,4) for _,end in cadence[w])),
        'Última final':clock(max(book[i][0]+d[i] for i,m in matches.items() if m['phase']=='final')),
        'Turnos F7/F8 – F11':f'{setup["turns"][0]} / {setup["turns"][1]}',
        'Descanso mínimo real (min)':min_rest,
        'Reserva mínima F7/F8 en eliminatorias (min)':min(d[i]-39 for i,m in matches.items() if m['category_id'] not in F11 and m['phase']!='group'),
        'Reserva mínima F11 en eliminatorias (min)':min(d[i]-43 for i,m in matches.items() if m['category_id'] in F11 and m['phase']!='group'),
        'Eliminatorias con al menos 8 min de reserva':sum(d[i]-(43 if m['category_id'] in F11 else 39)>=8 for i,m in matches.items() if m['phase']!='group'),
        'Eliminatorias con al menos 12 min de reserva':sum(d[i]-(43 if m['category_id'] in F11 else 39)>=12 for i,m in matches.items() if m['phase']!='group'),
        'Finales con al menos 12 min de reserva':sum(d[i]-(43 if m['category_id'] in F11 else 39)>=12 for i,m in matches.items() if m['phase']=='final'),
        'Viajes día 29 en la simulación':sample_moves,
        'Cota superior viajes día 29':sum(max(v) for v in moves.values()),
        'Cota inferior viajes día 29':sum(min(v) for v in moves.values()),
        'Espera extra en sede simulada (min-equipo)':sum(waits),
        'Máximo diario por equipo':max(peak.values()),
        'Equipos con posible 5+ partidos':sum(n>4 for n in peak.values()),
        'Infantil/Cadete con posible 5+':sum(n>4 and teams[t]['category_id'] in F11 for t,n in peak.items()),
        'Días-equipo con posible 5+':len(daily),
        'Cruces insulares el 27':sum(local),
        'Partidos de grupos el 27':len(local),
        'Cercanía CF Sant Rafel (media min de viaje estimados)':round(sum(rafel)/len(rafel),1),
        'Trayectorias verificadas':len(paths),
        'Parejas CD Génova verificadas':links,
        'Margen mínimo intersede CD Génova (min)':min(margins,default=None),
        'Pausa común el 29 (min)':min(t for t,_ in cadence[4])-max(end for _,end in cadence[3]),
    })
    return data,matches,teams,possible,d,values

def format_book(wb):
    for ws in wb:
        ws.freeze_panes='A2'
        ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:
            cell.font=Font(color='FFFFFF',bold=True)
            cell.fill=PatternFill('solid',fgColor='192B52')
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width=min(100,max(12,2+max(len(str(c.value or '')) for c in col)))

def agenda(sol,context):
    data,matches,teams,possible,d,metrics=context
    cats={c['id']:c['name'] for c in data['categories']}
    def label(m,side):
        if t:=m[f'{side}_team_id']:
            return teams[t]['name']
        origin=m[f'{side}_source']
        if ':' in origin:
            result,previous=origin.split(':',1)
            return ('Ganador de ' if result=='W' else 'Perdedor de ')+previous
        return origin[:-1]+'.º grupo '+origin[-1]
    headers=['Fecha','Inicio','Fin reglamentario','Fin reservado','Instalación','Campo','Categoría','Fase','Local u origen','Visitante u origen','Reserva sobre reglamentario (min)','ID']
    rows=[]
    for i,(t,w,v,p) in sol['partidos'].items():
        m=matches[i]
        rows.append([27+t//1440,clock(t),clock(t+(39 if p else 43)),clock(t+d[i]),VENUES[v],'F11' if not p else str(p),
            cats[m['category_id']],PHASE[m['phase']],label(m,'home'),label(m,'away'),d[i]-(39 if p else 43),i])
    return headers,sorted(rows)

def save_calendar(sol,context,target,*,by_pitch=False):
    _,matches,teams,possible,_,metrics=context
    headers,rows=agenda(sol,context)
    wb=Workbook()
    w=wb.active
    w.title='Validación'
    w.append(['Indicador','Resultado'])
    for item in metrics.items():
        w.append(item)
    views=[('Calendario',()),('Por instalación',(4,)),('Por categoría',(6,))]
    if by_pitch:
        views.insert(2,('Por campo',(4,5)))
    for name,keys in views:
        ws=wb.create_sheet(name)
        ws.append(headers)
        ordered=sorted(rows,key=lambda row:tuple(row[k] for k in (*keys,0,1))) if keys else rows
        for row in ordered:
            ws.append(row)
    for name,ids in [('Por equipo',teams.keys()),('Genova y CE Cide',('cad-02','u11-02','u11-03'))]:
        ws=wb.create_sheet(name)
        ws.append(['Equipo','Categoría equipo','Participación',*headers])
        for t in sorted(ids):
            for row in rows:
                i=row[-1]
                if t in possible[i]:
                    m=matches[i]
                    confirmed=t in (m['home_team_id'],m['away_team_id'])
                    ws.append([teams[t]['name'],teams[t]['category_id'],'Confirmada' if confirmed else 'Posible',*row])
    ws=wb.create_sheet('Finales')
    ws.append(headers)
    for row in rows:
        if row[7]=='Final':
            ws.append(row)
    format_book(wb)
    wb.save(target)
    check=load_workbook(target,read_only=True)
    assert check['Calendario'].max_row==147 and check['Finales'].max_row==7
    check.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('fuente',type=Path)
    parser.add_argument('destino',type=Path)
    parser.add_argument('--conservar',nargs='+')
    a=parser.parse_args()
    a.destino.mkdir(parents=True,exist_ok=True)
    base=read(a.base)
    verified={'G':(base,verify(base))}
    trials={}
    for file in sorted(a.fuente.glob('*.json')):
        sol=read(file)
        trials[file.stem]={k:v for k,v in sol.items() if k!='partidos'}
        if 'partidos' in sol:
            verified[file.stem]=(sol,verify(sol))
    (a.destino/'ejecuciones.json').write_text(json.dumps(trials,ensure_ascii=False,indent=2))
    report={k:context[-1] for k,(_,context) in verified.items()}
    (a.destino/'metricas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    wb=Workbook()
    ws=wb.active
    ws.title='Comparativa'
    ws.append(['Indicador',*verified])
    for key in report['G']:
        ws.append([key,*[report[n][key] for n in verified]])
    headers,_=agenda(base,verified['G'][1])
    protected=wb.create_sheet('Genova y CE Cide')
    protected.append(['Alternativa','Equipo','Categoría equipo','Participación',*headers])
    finals=wb.create_sheet('Finales')
    finals.append(['Alternativa',*headers])
    for code,(sol,context) in verified.items():
        _,matches,teams,possible,_,_=context
        _,rows=agenda(sol,context)
        for row in rows:
            i=row[-1]
            m=matches[i]
            if m['phase']=='final':
                finals.append([code,*row])
            for t in ('cad-02','u11-02','u11-03'):
                if t in possible[i]:
                    protected.append([code,teams[t]['name'],teams[t]['category_id'],
                        'Confirmada' if t in (m['home_team_id'],m['away_team_id']) else 'Posible',*row])
        if code!='G' and (not a.conservar or code in a.conservar):
            save_calendar(sol,context,a.destino/f'{code}-calendario.xlsx')
            (a.destino/f'{code}-solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
    format_book(wb)
    wb.save(a.destino/'Comparativa-calidad.xlsx')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':
    main()
