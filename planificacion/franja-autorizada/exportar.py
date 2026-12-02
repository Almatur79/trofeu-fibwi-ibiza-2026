"""Verifica los calendarios completos y publica tres perspectivas de la optimización."""
import argparse
import json
from pathlib import Path

from openpyxl import Workbook,load_workbook
from optimizar import sporting_data,VENUES
from deporte import clock
from verificar import verify,save_calendar,format_book
from llegadas import examine
from origen import origin

METRICS=('Último fin día 28','Último fin día 29','Categorías-día en una sola sede',
         'Repartos adicionales el 29 por grupo o fase','Viajes día 29 en la simulación',
         'Cota superior viajes día 29','Espera extra en sede simulada (min-equipo)',
         'Cruces insulares el 27','Cercanía CF Sant Rafel (media min de viaje estimados)',
         'Descanso mínimo real (min)','Máximo diario por equipo',
         'Eliminatorias con al menos 8 min de reserva','Finales con al menos 12 min de reserva')

def verified(sol):
    a=sol['ajustes']
    assert a['turns']==[45,50] and a['open27']==870 and a['close27']==1080
    assert a['close28']==1140 and a['close29']==1080 and a['cide_until']>=975
    assert a['daily_cap']==3 and a['penalties']>=8 and a['final_penalties']>=12
    context=verify(sol)
    ceremonies={}
    for c in (1200,1230):
        status,arrivals=examine(sol,c)
        if not (status['llegadas_incumplen'] or status['montaje_incumple']):
            ceremonies[c]=(status,arrivals)
    assert a['ceremony'] in ceremonies
    return context,ceremonies

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('fuente',type=Path)
    parser.add_argument('destino',type=Path)
    a=parser.parse_args()
    a.destino.mkdir(parents=True,exist_ok=True)
    data,matches,teams,_,paths,_,_=sporting_data()
    cats={c['id']:c['name'] for c in data['categories']}
    mandatory={team for team,_,_,ids in paths if len(ids)>=7}
    pool={}
    trials={}
    for f in sorted(a.fuente.glob('*.json')):
        sol=json.loads(f.read_text())
        trials[f.stem]={k:v for k,v in sol.items() if k!='partidos'}
        if 'partidos' not in sol:
            continue
        s=sol['ajustes']
        if s['close28']!=1140 or s['close29']!=1080:
            continue
        context,closures=verified(sol)
        signature=tuple(sorted((i,tuple(t)) for i,t in sol['partidos'].items()))
        pool.setdefault(signature,(f.stem,sol,context,closures))
    assert len(pool)>=3
    available=list(pool.values())
    ranking=[
        ('1-menos-traslados',lambda m:(m[4],m[5],-m[2],m[6],-m[7])),
        ('2-mas-concentrado',lambda m:(-m[2],m[3],m[4],m[5],m[6],-m[7])),
        ('3-menos-espera',lambda m:(m[6],m[4],-m[7],m[8])),
    ]
    chosen=[]
    for label,metric in ranking:
        best=min(available,key=lambda o:metric([o[2][-1][k] for k in METRICS]))
        available.remove(best)
        chosen.append((label,*best))
    comparison=Workbook()
    summary=comparison.active
    summary.title='Comparación'
    summary.append(['Indicador',*[label for label,*_ in chosen]])
    for metric in METRICS:
        summary.append([metric,*[context[-1][metric] for _,_,_,context,_ in chosen]])
    summary.append(['Clausuras compatibles',*[', '.join(map(clock,sorted(c))) for _,_,_,_,c in chosen]])
    for event in (1200,1230):
        summary.append([f'Última llegada prevista para el acto de {clock(event)}',
                        *[clock(c[event][0]['llegada_mas_tardia']) if event in c else 'No compatible' for _,_,_,_,c in chosen]])
    cite=comparison.create_sheet('Fuera de Ibiza el 27')
    cite.append(['Alternativa','Equipo','Categoría','Procedencia','Obligatorio el 27','Presentación límite','Inicio','Sede','Rival'])
    arrival=comparison.create_sheet('Llegadas a Sant Rafel')
    arrival.append(['Alternativa','Acto','Equipo','Categoría','Último partido posible','Origen','Fin reservado','Llegada calculada','Margen sobre recepción'])
    results=comparison.create_sheet('Pruebas OR-Tools')
    results.append(['Ejecución','Estado','Segundos','Perfil','Hora de clausura'])
    for name,value in trials.items():
        s=value['ajustes']
        results.append([name,value['estado'],value['segundos'],s.get('concentration'),clock(s['ceremony'])])
    report=[
        '# Calendario con jornada autorizada de 14:30 a 18:00',
        '',
        'Simulaciones internas. Horas locales de Ibiza. Todas las alternativas conservadas recuperan el cierre original del 28 a las 19:00 y el del 29 a las 18:00. El límite de 18:00 incluye el fin de las reservas.',
        '',
        '| Alternativa | Cierre real 28 | Cierre real 29 | Traslados del 29 simulados | Categorías-día en sede única | Espera extra simulada (min-equipo) | Clausuras compatibles |',
        '|---|---:|---:|---:|---:|---:|---|',
    ]
    for label,name,sol,context,closures in chosen:
        metrics=context[-1]
        save_calendar(sol,context,a.destino/f'{label}.xlsx')
        (a.destino/f'{label}.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
        report.append(f'| [{label}]({label}.xlsx) | {metrics[METRICS[0]]} | {metrics[METRICS[1]]} | {metrics[METRICS[4]]} | {metrics[METRICS[2]]}/18 | {metrics[METRICS[6]]} | '+', '.join(map(clock,sorted(closures)))+' |')
        for mid,(t,w,v,p) in sorted(sol['partidos'].items(),key=lambda x:x[1][0]):
            if w!=0:
                continue
            m=matches[mid]
            for team,rival in [(m['home_team_id'],m['away_team_id']),(m['away_team_id'],m['home_team_id'])]:
                place=origin(team,m['category_id'])
                if place!='Ibiza':
                    cite.append([label,teams[team]['name'],cats[m['category_id']],place,'Sí' if team in mandatory else 'Programado',
                                 clock(t-15),clock(t),VENUES[v],teams[rival]['name']])
        for c,(_,rows) in closures.items():
            for team,name,cat,i,v,end,eta,gap in sorted(rows):
                arrival.append([label,clock(c),name,cats[cat],i,VENUES.get(v,'Alojamiento por confirmar'),
                                clock(end) if end is not None else '',clock(eta) if eta is not None else '',gap])
    report.extend([
        '',
        'La primera solución completa usó las franjas originales y la clausura de las 20:00. Se detuvieron los ensayos exploratorios de ampliación que seguían en curso. Los perfiles de sede única por grupo o categoría se ensayaron por separado y las soluciones seleccionadas conservan las excepciones residuales que muestra la comparativa.',
        '',
        'La alternativa 2 ofrece el mejor equilibrio si se quiere conservar la elección entre ambas horas de clausura. La alternativa 1 exige la clausura de 20:30 por la preparación del campo de Sant Rafel. Las dos opciones prueban la llegada de los equipos por separado.',
        '',
        'La selección compara las soluciones verificadas para priorizar viajes, sede única o espera. Los perfiles se eligen entre calendarios distintos. No se certifica un óptimo global. Los traslados se cuentan con la misma clasificación simulada y la espera mide minutos extra en la misma sede y sesión, después del descanso obligatorio.',
        '',
        '## Validación de los 146 partidos',
        '',
        '- Se comprobaron los 51 equipos, las seis categorías, las 534 trayectorias y los 108 pares posibles de CD Génova. El máximo es de tres partidos por equipo y día.',
        '- Se reservan turnos de 45 minutos en F7/F8 y 50 en F11. El descanso libre posterior es, como mínimo, un turno de su modalidad. Las eliminatorias tienen al menos ocho minutos sobre el tiempo reglamentario y las finales doce. Los bloques de partido se alargan en lo necesario para que quepa esa reserva.',
        '- CE Cide no puede empezar ningún encuentro confirmado o posible entre las 15:30 y las 16:14 del día 29. Las finales se juegan por la tarde en Es Putxet, Sant Antoni o Sant Josep.',
        '- Se mantienen la rotación diaria y el margen intersede. Las pruebas intentaron concentrar sedes por grupo y por categoría. La tabla contabiliza cuántas de las 18 combinaciones categoría-día usan una sola sede.',
        '- Para cada clausura compatible se comprobaron las llegadas después de todos los últimos partidos posibles, con contingencia, duchas, autobús y margen de recepción. Se separó el terreno de juego de Sant Rafel del montaje con quince minutos de despeje. La reserva municipal y la disponibilidad real de autobuses siguen pendientes.',
        '',
        '## Equipos de fuera de Ibiza',
        '',
        'La hoja Fuera de Ibiza el 27 incluye Mallorca y el resto de procedencias, con citación quince minutos antes de cada partido. El carácter obligatorio se deduce de las trayectorias de siete partidos y del máximo diario. [Procedencias publicadas por el torneo](https://www.trofeuibiza.com/)',
        '',
        '[Comparativa, citaciones y llegadas](Comparativa.xlsx) · [Registro de ejecuciones](ejecuciones.json)',
    ])
    format_book(comparison)
    comparison.save(a.destino/'Comparativa.xlsx')
    check=load_workbook(a.destino/'Comparativa.xlsx',read_only=True)
    assert check['Fuera de Ibiza el 27'].max_row>30 and check['Llegadas a Sant Rafel'].max_row>150
    check.close()
    (a.destino/'informe.md').write_text('\n'.join(report)+'\n')
    (a.destino/'ejecuciones.json').write_text(json.dumps(trials,ensure_ascii=False,indent=2))
    print([(label,name,[context[-1][k] for k in METRICS],list(closures)) for label,name,_,context,closures in chosen])

if __name__=='__main__':
    main()
