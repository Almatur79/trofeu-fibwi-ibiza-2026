"""Compara búsquedas completas y exporta las agendas del 27 y la clausura."""
import argparse
import json
from collections import Counter,defaultdict
from pathlib import Path

from openpyxl import Workbook,load_workbook
from llegadas import examine
from optimizar import LOCAL,VENUES,sporting_data,block
from deporte import clock
from verificar import verify,save_calendar,format_book

VARIANTS={
 'A':'15:00–17:30, sede única por grupo',
 'B':'14:30–17:00, sede única por grupo',
 'C':'15:00–18:00, sede única por grupo',
 'D':'15:00–17:00, tres partidos de Infantil B en dos sedes',
 'E':'Combinaciones y reducción de las ampliaciones',
}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('fuente',type=Path)
    parser.add_argument('destino',type=Path)
    args=parser.parse_args()
    args.destino.mkdir(parents=True,exist_ok=True)
    data,matches,teams,groups,paths,_,_=sporting_data()
    cats={c['id']:c['name'] for c in data['categories']}
    mandatory={team for team,_,_,ids in paths if len(ids)>=7}
    def local(t):
        return int(t[-2:]) in LOCAL[teams[t]['category_id']]
    attempts=defaultdict(list)
    winners=defaultdict(list)
    for f in sorted(args.fuente.glob('*.json')):
        sol=json.loads(f.read_text())
        s=sol['ajustes']
        key=(s['variant'],s['ceremony'])
        attempts[key].append((f.stem,sol))
        if sol.get('partidos'):
            assert sol['ajustes']['daily_cap']==3
            context=verify(sol)
            audit,arrivals=examine(sol,s['ceremony'])
            assert audit['carga_max']<=3 and not audit['llegadas_incumplen'] and not audit['montaje_incumple']
            listed={t for i,(_,w,_,_) in sol['partidos'].items() if w==0 for t in (matches[i]['home_team_id'],matches[i]['away_team_id'])}
            assert mandatory<=listed
            winners[key].append((f.stem,sol,context,audit,arrivals,listed))
    wb=Workbook()
    w=wb.active
    w.title='Comparación'
    w.append(['Alternativa','Ceremonia','Inviables','Sin resolver','Soluciones completas','Mejor solución','Fin del 28','Fin del 29','Traslados simulados el 29'])
    named=wb.create_sheet('Equipos obligatorios el 27')
    named.append(['Equipo','Categoría','Grupo','Origen deportivo','Motivo'])
    outside=wb.create_sheet('Partidos y llegadas el 27')
    outside.append(['Alternativa','Equipo','Categoría','Origen deportivo','Hora','Sede','Presentación límite','Rival'])
    arrivals_sheet=wb.create_sheet('Llegadas a la clausura')
    arrivals_sheet.append(['Alternativa','Equipo','Categoría','Último partido posible','Ciudad deportiva de origen','Fin reservado','Llegada estimada','Holgura sobre objetivo'])
    log=wb.create_sheet('Ejecuciones')
    log.append(['Prueba','Resultado','Segundos','Apertura 27','Cierre 27','Cierre 28','Cierre 29','Clausura','Turnos','Penaltis'])
    for t in sorted(mandatory,key=lambda t:(local(t),teams[t]['category_id'],teams[t]['name'])):
        team=teams[t]
        named.append([team['name'],cats[team['category_id']],team['group_name'],'Ibiza/Mallorca' if local(t) else 'Fuera de Ibiza/Mallorca',
                      'Puede disputar siete partidos. En 28 y 29 caben seis.'])
    def append_agendas(target,sol,arr):
        for i,(t,window,site,p) in sorted(sol['partidos'].items(),key=lambda x:x[1][0]):
            if window!=0:
                continue
            m=matches[i]
            for me,rival in [(m['home_team_id'],m['away_team_id']),(m['away_team_id'],m['home_team_id'])]:
                outside.append([target,teams[me]['name'],cats[m['category_id']],
                    'Ibiza/Mallorca' if local(me) else 'Fuera de Ibiza/Mallorca',clock(t),VENUES[site],clock(t-15),teams[rival]['name']])
        for tid,team,cat,i,vv,end,arrival,gap in sorted(arr):
            arrivals_sheet.append([target,team,cats[cat],i,VENUES.get(vv,'Alojamiento por confirmar'),
                                   clock(end) if end is not None else '',clock(arrival) if arrival is not None else '',gap])

    report=[
        '# Viabilidad del calendario completo · 27–29 de diciembre de 2026',
        '',
        'Simulaciones internas. Horas locales de Ibiza. Todas las búsquedas se ejecutan sobre los 146 encuentros, los 51 equipos y las 6 categorías de la foto deportiva.',
        '',
        '## Escenarios independientes',
        '',
        '| Escenario | Modificación ensayada | Acto 20:00 | Acto 20:30 |',
        '|---|---|---|---|',
    ]
    outputs=[]
    for v,label in VARIANTS.items():
        statuses=[]
        for c in (1200,1230):
            options=winners[v,c]
            tests=attempts[v,c]
            count=Counter(x['estado'] for _,x in tests)
            chosen=None
            if options:
                def changes(option):
                    s=option[1]['ajustes']
                    v28=option[2][-1]['Último fin día 28']
                    hour,minute=map(int,v28.split(':'))
                    extra28=max(0,60*hour+minute-1140)
                    extra27=max(0,900-s['open27'])+max(0,s['close27']-1020)
                    return (int(bool(extra27))+int(bool(extra28))+int(s['split27']),extra27+extra28) if v=='E' else (int(bool(extra28)),0)
                chosen=min(options,key=lambda o:(
                    *changes(o),
                    o[1]['ajustes']['turns']!=[45,50] if v!='E' else False,
                    o[2][-1]['Último fin día 28'],
                    o[2][-1]['Viajes día 29 en la simulación'],
                    o[2][-1]['Cota superior viajes día 29'],
                    o[2][-1]['Último fin día 29'],sum(not local(t) for t in o[-1])))
            if chosen:
                name,sol,context,audit,arr,listed=chosen
                stats=context[-1]
                target=f'{v}-{clock(c).replace(":","")}'
                outcome='Viable con ampliación adicional del 28' if stats['Último fin día 28']>'19:00' else 'Viable'
                status=f'[{outcome}]({target}-calendario.xlsx)'
                save_calendar(sol,context,args.destino/f'{target}-calendario.xlsx')
                (args.destino/f'{target}-solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
                outputs.append((target,name,sol,audit,listed))
                w.append([v,clock(c),count['INFEASIBLE'],count['UNKNOWN'],len(options),name,stats['Último fin día 28'],
                          stats['Último fin día 29'],stats['Viajes día 29 en la simulación']])
                append_agendas(target,sol,arr)
            elif tests:
                status='Sin calendario verificado' if count['UNKNOWN'] else 'Inviable en los modelos ensayados'
                w.append([v,clock(c),count['INFEASIBLE'],count['UNKNOWN'],0])
            else:
                status='Sin prueba independiente'
                w.append([v,clock(c),0,0,0])
            statuses.append(status)
        report.append(f'| {v} | {label} | {statuses[0]} | {statuses[1]} |')
    selected_e=next((x for x in outputs if x[0]=='E-2030'),None)
    if selected_e:
        name,sol,context,audit,arr,listed=min(winners['E',1230],key=lambda o:(o[2][-1]['Viajes día 29 en la simulación'],
            o[2][-1]['Cota superior viajes día 29'],o[2][-1]['Último fin día 28']))
        if name!=selected_e[1]:
            target='E-2030-menos-traslados'
            save_calendar(sol,context,args.destino/f'{target}-calendario.xlsx')
            (args.destino/f'{target}-solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
            outputs.append((target,name,sol,audit,listed))
            append_agendas(target,sol,arr)
    for runs in attempts.values():
        for name,sol in runs:
            s=sol['ajustes']
            log.append([name,sol['estado'],sol['segundos'],clock(s['open27']),clock(s['close27']),clock(s['close28']),
                        clock(s['close29']),clock(s['ceremony']),' / '.join(map(str,s['turns'])),f'{s["penalties"]} y {s.get("final_penalties",0)}'])
    report.extend([
        '',
        'Los estados de CP-SAT se conservan por ejecución. INFEASIBLE se aplica a la configuración indicada. UNKNOWN significa que la búsqueda no resolvió la viabilidad. Las pruebas que permiten partidos el 28 hasta las 20:00 se identifican como ampliación adicional de estudio. Las que mantienen el cierre a las 19:00 comprueban el efecto independiente del cambio del 27.',
        '',
        'Se mantuvieron el cupo de tres en todas las trayectorias, la protección de CD Génova y CE Cide, descansos por modalidad, dependencias, rotación, exclusión F11 frente a F7/F8, seis finales en sedes autorizadas y margen de viaje a Sant Rafel. Se ensayaron turnos de referencia de 45/50 minutos y compactos de 42/44, con 8 minutos para tandas en eliminatorias y 12 en las finales. La preparación de Sant Rafel se presupone dos horas antes del acto y el acceso municipal sigue pendiente.',
        '',
        '## Llegadas del 27',
        '',
        f'**{len(mandatory)} equipos tienen que jugar el día 27 en todas las alternativas.** Son los equipos con una trayectoria posible de siete partidos. Con un máximo de tres el 28 y tres el 29, necesitan al menos uno el primer día. El Excel enumera este grupo y distingue los participantes adicionales en cada solución completa.',
        '',
        '| Equipo de fuera de Ibiza o Mallorca | Categoría |',
        '|---|---|',
    ])
    for t in sorted(mandatory):
        if not local(t):
            report.append(f'| {teams[t]["name"]} | {cats[teams[t]["category_id"]]} |')
    report.extend([
        '',
        'La sede y la hora exactas del primer partido solo se consideran asignadas en un calendario validado. Para B, un encuentro a las 14:30 exige presentarse en el campo a las 14:15. Hay que contrastar cada citación con vuelo o ferry, equipaje y traslado. Las procedencias publicadas identifican a Ultimate Madrid como equipo de Madrid. [Inscritos oficiales](https://www.trofeuibiza.com/)',
        '',
        '## Calendarios y condiciones adicionales',
        '',
    ])
    for target,name,sol,audit,listed in outputs:
        s=sol['ajustes']
        outsiders=', '.join(teams[t]['name']+' ('+cats[teams[t]['category_id']]+')' for t in sorted(listed) if not local(t))
        summary=verify(sol)[-1]
        report.append(f'- [{target}]({target}-calendario.xlsx) · Jornada 27 {clock(s["open27"])}–{clock(s["close27"])}. Fin real el 28 {summary["Último fin día 28"]}. Fin real el 29 {summary["Último fin día 29"]}. Turnos {summary["Turnos F7/F8 – F11"]}. Traslados del 29 {summary["Viajes día 29 en la simulación"]} en una simulación coherente. Última llegada calculada a Sant Rafel {clock(audit["llegada_mas_tardia"])}. Equipos de fuera de Ibiza/Mallorca el 27: {outsiders}.')
    if not outputs:
        report.append('No se exporta un calendario deportivo. El Excel distingue las obligaciones de llegada, que sí se deducen de los datos, de horarios de partido todavía sin asignar.')
    report.extend(['','Para E se priorizaron las modificaciones verificadas con menos cambios y menos minutos ampliados. El mínimo global sigue abierto.','', '[Excel de comparación y llegadas](Estudio-ampliacion.xlsx) · [Registro completo de ejecuciones](ejecuciones.json)'])
    format_book(wb)
    wb.save(args.destino/'Estudio-ampliacion.xlsx')
    check=load_workbook(args.destino/'Estudio-ampliacion.xlsx',read_only=True)
    assert check['Equipos obligatorios el 27'].max_row==len(mandatory)+1
    check.close()
    (args.destino/'informe.md').write_text('\n'.join(report)+'\n')
    (args.destino/'ejecuciones.json').write_text(json.dumps({name:{k:z for k,z in s.items() if k!='partidos'} for runs in attempts.values() for name,s in runs},ensure_ascii=False,indent=2))
    print('Resultados',[(k,len(v)) for k,v in winners.items() if v], 'Equipos obligatorios',len(mandatory),flush=True)

if __name__=='__main__':
    main()
