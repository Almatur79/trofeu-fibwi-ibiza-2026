"""Verificación, comparación y entrega del calendario candidato."""
import argparse
import json
from collections import defaultdict
from itertools import product
from pathlib import Path

from openpyxl import Workbook,load_workbook
from optimizar import sporting_data,hours,Scenario,VENUES,travel_time,F11
from deporte import clock
from verificar import verify,agenda,format_book
from llegadas import examine
from informe import gaps

SHEETS=['Calendario general','Calendario por instalación','Calendario por campo',
        'Calendario por categoría','Calendario por equipo','Desplazamientos',
        'Descansos y calentamientos','Finales y clausura','Validación de restricciones']

def assess(sol):
    a=sol['ajustes']
    assert a['warmup']==5 and not a.get('use_group_margin')
    assert a['turns']==[45,50] and a['daily_cap']==3
    assert a['open27']==870 and a['close27']==1080 and a['close28']<=1200 and a['close29']<=1110
    assert a['ceremony']==1230 and a['penalties']>=8 and a['final_penalties']>=12 and a['cide_until']>=975
    context=verify(sol)
    result,arrivals=examine(sol,1230)
    assert result['carga_max']==3 and not result['llegadas_incumplen'] and not result['montaje_incumple']
    _,matches,teams,_,duration,metrics=context
    _,_,_,_,paths,_,_=sporting_data()
    book=sol['partidos']
    transitions=gaps(sol)
    assert min(e-s for _,_,_,s,e in transitions)>=5
    same_session=sum(e-s>=10 and book[i][1]==book[j][1] for _,i,j,s,e in transitions)
    legs=defaultdict(set)
    lunch=set()
    per_team=set()
    spans=hours(Scenario(**sol['condiciones']),a)
    for tid,rank,win,ids in paths:
        ordered=sorted(ids,key=lambda i:book[i][0])
        for i,j in zip(ordered,ordered[1:]):
            t,w,v,_=book[i]
            u,x,z,_=book[j]
            if t//1440!=u//1440:
                continue
            category=teams[tid]['category_id']
            rest=a['turns'][int(category in F11)]
            gap=u-t-duration[i]
            assert gap>=rest+5
            per_team.add((tid,i,j,rest))
            if (w,x) in ((1,2),(3,4)):
                if t%1440+duration[i]>spans[w][2]-rest and u%1440<spans[x][1]+rest:
                    lunch.add((tid,i,j))
            if v!=z:
                assert gap>=travel_time(v,z)+5
                legs[tid,i,j].add((rank,win))
    _,_,_,groups,_,_,_=sporting_data()
    places={(teams[t]['category_id'],str(rank)+teams[t]['group_name']):t
            for members in groups.values() for rank,t in enumerate(sorted(members),1)}
    ranks={team:int(code[:-1]) for (_,code),team in places.items()}
    wins={}
    for m in matches.values():
        if m['phase']=='semifinal':
            wins[places[m['category_id'],m['home_source']]]=True
            wins[places[m['category_id'],m['away_source']]]=False
    total_moves=sum((ranks[t],wins.get(t,True)) in outcomes for (t,i,j),outcomes in legs.items())
    stats={**metrics,'Descanso mínimo antes de calentar (min)':metrics['Descanso mínimo real (min)']-5,'Transiciones en el mismo terreno':len(transitions),'Hueco mínimo (min)':min(e-s for _,_,_,s,e in transitions),
           'Transiciones con diez minutos o más':sum(e-s>=10 for _,_,_,s,e in transitions),
           'Transiciones de diez minutos o más dentro de una sesión':same_session,
           'Pares posibles último turno / primer turno':len(lunch),'Última llegada prevista a Sant Rafel':clock(result['llegada_mas_tardia']),
           'Fin reservado del último partido en Sant Rafel':clock(result['ultimo_fin_rafel']) if result['ultimo_fin_rafel'] else 'Sin partidos',
           'Traslados posibles distintos en las tres jornadas':len(legs),'Viajes en toda la simulación':total_moves}
    # Para los dos equipos de Sant Rafel, se conserva la cercanía de los
    # encuentros confirmados y el peor recorrido de clasificación por separado.
    def site_minutes(i):
        site=book[i][2]
        return travel_time(site,'rafel')-15 if site!='rafel' else 0
    for tid,team in teams.items():
        if team['name']!='CF Sant Rafel':
            continue
        category=team['category_id'].upper()
        stats[f'CF Sant Rafel {category} · min acumulados a sedes confirmadas']=sum(site_minutes(i) for i,m in matches.items()
                if tid in (m['home_team_id'],m['away_team_id']))
        stats[f'CF Sant Rafel {category} · peor trayectoria estimada (min)']=max(sum(site_minutes(i) for i in ids)
                for t,rank,win,ids in paths if t==tid)
    return context,stats,legs,transitions,arrivals,lunch,per_team

def workbook(sol,info,baseline,output):
    context,stats,legs,transitions,arrivals,lunch,per_team=info
    data,matches,teams,possible,duration,_=context
    cats={c['id']:c['name'] for c in data['categories']}
    book=sol['partidos']
    headers,rows=agenda(sol,context)
    by_id={r[-1]:r for r in rows}
    def fixture(i):
        r=by_id[i]
        return f'{r[8]} – {r[9]}'
    wb=Workbook()
    wb.remove(wb.active)
    sheets={title:wb.create_sheet(title) for title in SHEETS}
    for title,key in zip(SHEETS[:4],(None,4,5,6)):
        ws=sheets[title]
        ws.append(headers)
        if key==5:
            view=sorted(rows,key=lambda a:(a[4],a[5],a[0],a[1]))
        elif key is None:
            view=rows
        else:
            view=sorted(rows,key=lambda a:(a[key],a[0],a[1]))
        for row in view:
            ws.append(row)
    personal=sheets[SHEETS[4]]
    personal.append(['Equipo','Categoría del equipo','Participación','Presentación límite',*headers])
    for tid,t in sorted(teams.items(),key=lambda z:(cats[z[1]['category_id']],z[1]['name'])):
        for row in rows:
            i=row[-1]
            if tid not in possible[i]:
                continue
            m=matches[i]
            confirmed=tid in (m['home_team_id'],m['away_team_id'])
            personal.append([t['name'],cats[t['category_id']],'Confirmada' if confirmed else 'Posible según clasificación',
                             clock(book[i][0]-15),*row])
    trips=sheets[SHEETS[5]]
    trips.append(['Equipo','Categoría','Día','Partido previo','Sede previa','Fin reservado','Siguiente partido','Sede siguiente',
                  'Inicio','Viaje + citación (min)','Holgura tras viaje y calentamiento (min)','Trayectorias con este traslado'])
    for (team,i,j),scenarios in sorted(legs.items(),key=lambda x:(book[x[0][1]][0],teams[x[0][0]]['name'])):
        t,_,v,_=book[i]
        u,_,z,_=book[j]
        margin=travel_time(v,z)
        trips.append([teams[team]['name'],cats[teams[team]['category_id']],27+t//1440,fixture(i),VENUES[v],clock(t+duration[i]),
                      fixture(j),VENUES[z],clock(u),margin,u-t-duration[i]-margin-5,len(scenarios)])
    rest=sheets[SHEETS[6]]
    rest.append(['Tipo','Día','Terreno o equipo','Campo','Partido anterior','Siguiente partido',
                 'Fin reservado','Siguiente inicio','Hueco (min)','Diez minutos o más','Descanso exigido antes de calentar (min)'])
    for (v,i,j,s,e),lanes in sorted(transitions.items(),key=lambda x:(x[0][3],x[0][0])):
        rest.append(['Calentamiento en campo',27+s//1440,VENUES[v],', '.join(map(str,sorted(lanes))),fixture(i),fixture(j),
                     clock(s),clock(e),e-s,'Sí' if e-s>=10 else ''])
    for tid,i,j,minimum in sorted(per_team,key=lambda x:(book[x[1]][0],teams[x[0]]['name'],x[2])):
        t,_,_,_=book[i]
        u,_,_,_=book[j]
        rest.append(['Descanso posible del equipo',27+t//1440,teams[tid]['name'],'',fixture(i),fixture(j),
                     clock(t+duration[i]),clock(u),u-t-duration[i],'',minimum])
    for tid,i,j in sorted(lunch,key=lambda x:(book[x[1]][0],teams[x[0]]['name'])):
        t,_,_,_=book[i]
        u,_,_,_=book[j]
        rest.append(['Posible último turno / primer turno',27+t//1440,teams[tid]['name'],'',fixture(i),fixture(j),
                     clock(t+duration[i]),clock(u),u-t-duration[i],''])
    ceremony=sheets[SHEETS[7]]
    ceremony.append(['Tipo','Día','Equipo o categoría','Partido u origen','Instalación','Campo','Inicio o fin previo',
                     'Fin reservado o llegada','Holgura antes de las 20:15 (min)'])
    for row in rows:
        if matches[row[-1]]['phase']=='final':
            ceremony.append(['Final',29,row[6],fixture(row[-1]),row[4],row[5],row[1],row[3],''])
    ceremony.append(['Clausura',29,'6 categorías','Entrega conjunta','Sant Rafel','','20:30','',''])
    ceremony.append(['Montaje',29,'Organización','Acceso municipal pendiente','Sant Rafel','','18:30','',''])
    ceremony.append(['Transporte desde alojamientos',29,'Delegaciones sin partido el 29',
                     'Embarque 19:05, salida 19:15. Ruta estimada hasta 35 min, 10 de tráfico y 5 de desembarque.',
                     'Punto de recogida por confirmar','','19:15','20:05',10])
    for tid,name,cat,i,v,end,eta,gap in sorted(arrivals,key=lambda x:(x[1],x[4],x[5] or 0)):
        ceremony.append(['Llegada posible',29,name,fixture(i) if i else 'Salida desde alojamiento',
                         VENUES.get(v,'Alojamiento por confirmar'),'',clock(end) if end is not None else '',
                         clock(eta) if eta is not None else '20:05 (plan provisional)',gap if eta is not None else 10])
    audit=sheets[SHEETS[8]]
    audit.append(['Indicador','Base de 5 min','Candidato','Control'])
    for key,value in stats.items():
        audit.append([key,baseline.get(key),value,'Verificado'])
    for row in [
        ('Inventario',None,'146 partidos, 51 equipos, 6 categorías','Verificado'),
        ('F11 y F7/F8 simultáneos',None,'F11 ocupa las dos mitades de una instalación','Sin solapamientos'),
        ('CD Génova',None,'108 pares. Traslado y calentamiento incluidos','Sin coincidencias'),
        ('CE Cide',None,'Sin inicios posibles entre 15:30 y 16:14 del 29','Verificado'),
        ('CF Sant Rafel',None,'Distancia estimada confirmada y peor trayectoria por equipo sin aumento','Preferencia comparada'),
        ('Reservas de penaltis',None,'8 min en eliminatorias y 12 en finales','Separadas del calentamiento'),
        ('Llegadas',None,'Las estimaciones incluyen ducha, autobús y contingencia','Margen comprobado'),
        ('Autobuses y acceso municipal',None,'Servicios y reserva por confirmar','Pendiente operativo'),
        ('Candidatura',None,'Para aprobación. Horas locales de Ibiza.','Simulación interna'),
    ]:
        audit.append(row)
    format_book(wb)
    from openpyxl.styles import PatternFill
    green=PatternFill('solid',fgColor='E0F3E9')
    yellow=PatternFill('solid',fgColor='FFF3CD')
    for row in rest.iter_rows(min_row=2):
        if row[0].value=='Calentamiento en campo':
            row[8].fill=green if row[8].value>=10 else yellow
        elif row[0].value=='Posible último turno / primer turno':
            row[0].fill=yellow
    wb.save(output)
    check=load_workbook(output,read_only=True)
    assert check.sheetnames==SHEETS
    for name in SHEETS[:4]:
        assert check[name].max_row==147
    assert check[SHEETS[4]].max_row>147 and check[SHEETS[6]].max_row>100
    check.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('pruebas',type=Path)
    parser.add_argument('destino',type=Path)
    a=parser.parse_args()
    base=json.loads(a.base.read_text())
    reference=assess(base)[1]
    pool=[('base',base,assess(base))]
    runs={}
    for path in sorted(a.pruebas.glob('*.json')):
        sol=json.loads(path.read_text())
        runs[path.stem]={k:v for k,v in sol.items() if k!='partidos'}
        if 'partidos' in sol:
            pool.append((path.stem,sol,assess(sol)))
    def score(entry):
        m=entry[2][1]
        return (-m['Transiciones con diez minutos o más'],m['Viajes en toda la simulación'],m['Viajes día 29 en la simulación'],
                m['Cota superior viajes día 29'],-m['Categorías-día en una sola sede'],
                m['Repartos adicionales el 29 por grupo o fase'],m['Espera extra en sede simulada (min-equipo)'],
                m['Pares posibles último turno / primer turno'],m['Último fin día 28'],m['Último fin día 29'])
    proximity=[k for k in reference if k.startswith('CF Sant Rafel ')]
    admissible=[o for o in pool if all(o[2][1][k]<=reference[k] for k in proximity)]
    name,sol,info=min(admissible,key=score)
    a.destino.mkdir(parents=True,exist_ok=True)
    workbook(sol,info,reference,a.destino/'Calendario-candidato.xlsx')
    (a.destino/'solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
    (a.destino/'ejecuciones.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2))
    values=info[1]
    output={'calendario':name,'base':reference,'candidato':values,'alternativas':{n:o[1] for n,_,o in pool}}
    (a.destino/'comparacion.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
    keys=['Hueco mínimo (min)','Transiciones con diez minutos o más','Transiciones de diez minutos o más dentro de una sesión',
          'Viajes en toda la simulación','Viajes día 29 en la simulación','Cota superior viajes día 29','Categorías-día en una sola sede',
          'Repartos adicionales el 29 por grupo o fase','Espera extra en sede simulada (min-equipo)',
          'Pares posibles último turno / primer turno','Último fin día 28','Último fin día 29','Última llegada prevista a Sant Rafel',
          'Cercanía CF Sant Rafel (media min de viaje estimados)',*proximity]
    lines=['# Validación del calendario candidato','',
           'Candidato a aprobación. Horas locales de Ibiza. El Excel contiene las nueve vistas operativas.',
           '', '| Control | Base de 5 min | Candidato |','|---|---:|---:|']
    for k in keys:
        lines.append(f'| {k} | {reference[k]} | {values[k]} |')
    lines.extend(['','Se validaron 146 partidos, 51 equipos, seis categorías, 534 trayectorias y 108 pares posibles de CD Génova. '
        'Los huecos se miden desde el fin reservado del partido previo. Fútbol 11 ocupa ambas mitades y ninguna puede usarse de manera simultánea para fútbol 7/8. '
        'Se mantuvieron el cupo de tres, el turno completo de descanso antes del calentamiento, la exclusión de CE Cide y la rotación. Para CF Sant Rafel se protege la distancia de sus partidos confirmados y el peor recorrido estimado en cada categoría. La media sobre todas las sedes posibles se muestra por separado.',
        '',
        'Las transiciones totales incluyen pausas entre sesiones. La comparativa también muestra las que ocurren dentro de una misma sesión. '
        'Los traslados y las esperas simulados usan el mismo criterio de clasificación. La espera excluye el turno obligatorio, los cinco minutos de calentamiento, la pausa de mediodía y los traslados. Los casos posibles alrededor de la comida se marcan para la organización. '
        'La llegada a Sant Rafel incluye ducha, autobús y margen de contingencia. Las delegaciones sin partido el 29 tienen una salida provisional desde su alojamiento a las 19:15. Las rutas de alojamiento, el acceso municipal y los autobuses siguen pendientes de confirmación.',
        '',
        'El candidato maximiza los huecos de diez minutos entre los calendarios verificados, con un objetivo que contó exactamente esos huecos en las búsquedas con orden y sedes fijos o con las horas fijas. '
        'El máximo global para todas las combinaciones de sedes y horarios queda abierto.',
        '',
        '[Excel candidato](Calendario-candidato.xlsx) · [Registro de ejecuciones](ejecuciones.json)'])
    (a.destino/'informe.md').write_text('\n'.join(lines)+'\n')
    print(name,[(k,reference[k],values[k]) for k in keys],flush=True)

if __name__=='__main__':
    main()
