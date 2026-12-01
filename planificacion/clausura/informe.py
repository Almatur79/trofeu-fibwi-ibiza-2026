"""Verifica los calendarios y documenta el margen real para la clausura."""
import argparse
import json
from collections import Counter,defaultdict
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent/'calidad'))

from openpyxl import Workbook,load_workbook
from comparar import read,verify,format_book,save_calendar
from deporte import clock
from optimizar import sporting_data,VENUES,block
from logistica import timing

SOURCES=[
    ('Ficha municipal del complejo','https://visit.santantoni.net/deporte/instalaciones-deportivas/complejo-deportivo-de-sant-rafel/'),
    ('Ordenanza municipal y autorización de uso','https://transparencia.santantoni.net/t/normativa/1022'),
    ('Programa público de Navidad 2026','https://lavozdeibiza.com/que-hacer-en-ibiza-y-formentera/navidad-en-sant-antoni-2026-programa-completo-dia-por-dia/'),
    ('Cobertura de Sporttia en Sant Antoni','https://www.noudiari.es/noticias-ibiza-formentera-sidebar/sant-antoni-habilita-una-aplicacion-para-la-reserva-de-las-instalaciones-deportivas-municipales/'),
]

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

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('fuente',type=Path)
    parser.add_argument('destino',type=Path)
    parser.add_argument('calidad',type=Path)
    a=parser.parse_args()
    a.destino.mkdir(parents=True,exist_ok=True)
    records={}
    found=defaultdict(list)
    for p in sorted(a.fuente.glob('*.json')):
        sol=read(p)
        records[p.stem]={k:v for k,v in sol.items() if k!='partidos'}
        if 'partidos' in sol and not sol['ajustes'].get('diagnostic_only'):
            ceremony=sol['ajustes']['ceremony']
            context=verify(sol)
            result,arr=examine(sol,ceremony)
            assert result['carga_max']<=3
            assert not (result['llegadas_incumplen'] or result['montaje_incumple'])
            found[ceremony].append((p.stem,sol,context,result,arr))
    wb=Workbook()
    w=wb.active
    w.title='Decisión'
    w.append(['Ceremonia','Control CP-SAT','Montaje desde','Recepción equipos hasta','Reserva municipal'])
    for c in (1200,1230):
        w.append([clock(c),f'{len(found[c])} calendarios verificados',clock(c-120),clock(c-15),'Pendiente de confirmación'])
    sites=wb.create_sheet('Por sede')
    sites.append(['Ceremonia','Origen','Fin deportivo límite','Apertura montaje Sant Rafel','Último inicio de embarque','Última salida del bus','Llegada límite'])
    for c in (1200,1230):
        for v,name in VENUES.items():
            r=timing(c,v)
            sites.append([clock(c),name,clock(r['latest_end']),clock(r['setup']) if r['setup'] is not None else '',
                          clock(c-15-r['to_site']) if v!='rafel' else 'A pie',
                          clock(c-15-r['to_site']+10) if v!='rafel' else 'A pie',clock(c-15)])
    audit=wb.create_sheet('Auditoría de calendarios')
    audit.append(['Calendario previo','Ceremonia','Máximo diario','Días-equipo que exceden 3','Pares equipo-partido con llegada tardía','Partidos que invaden montaje','Fin en Sant Rafel','Llegada más tardía'])
    prev_files=['1830-finales12-ampliado','ref-con-reservas','reserva-calidad-conjunta','reserva8-menos-viajes']
    for name in prev_files:
        sol=read(a.calidad/f'{name}-solucion.json')
        for c in (1200,1230):
            stats,_=examine(sol,c)
            audit.append([name,clock(c),stats['carga_max'],stats['carga_incumple'],stats['llegadas_incumplen'],
                          stats['montaje_incumple'],clock(stats['ultimo_fin_rafel']) if stats['ultimo_fin_rafel'] else '',
                          clock(stats['llegada_mas_tardia']) if stats['llegada_mas_tardia'] else ''])
    arrivals=wb.create_sheet('Llegadas por equipo')
    arrivals.append(['Ceremonia','Equipo','Categoría','Último partido posible del 29','Origen','Fin reservado','Llegada de cálculo','Holgura sobre recepción'])
    for c,options in sorted(found.items()):
        if not options:
            continue
        name,sol,context,stats,entries=min(options,key=lambda x:(x[3]['llegada_mas_tardia'],x[2][-1]['Viajes día 29 en la simulación']))
        save_calendar(sol,context,a.destino/f'Clausura-{c}-calendario.xlsx')
        (a.destino/f'Clausura-{c}-solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
        for tid,name,cat,i,v,end,arrival,gap in sorted(entries):
            arrivals.append([clock(c),name,cat,i,VENUES.get(v,'Alojamiento, por confirmar'),
                             clock(end) if end is not None else '',clock(arrival) if arrival is not None else '',gap])
    if arrivals.max_row==1:
        arrivals.append(['Calendario pendiente','La hoja Por sede contiene las ventanas objetivo de traslado'])
    runs=wb.create_sheet('Pruebas OR-Tools')
    runs.append(['Prueba','Resultado','Segundos','Turnos','Reserva general y final'])
    for name,t in records.items():
        s=t['ajustes']
        runs.append([name,t['estado'],t['segundos'],' / '.join(map(str,s['turns'])),f'{s["penalties"]} y {s.get("final_penalties",0)}'])
    sources=wb.create_sheet('Fuentes')
    sources.append(['Fuente','Enlace'])
    for item in SOURCES:
        sources.append(item)
    format_book(wb)
    excel=a.destino/'Clausura-Sant-Rafel.xlsx'
    wb.save(excel)
    check=load_workbook(excel,read_only=True)
    assert check['Por sede'].max_row==13 and check['Auditoría de calendarios'].max_row==9
    check.close()
    out=[
        '# Clausura y entrega de premios · 29 de diciembre de 2026',
        '',
        'Simulación interna. Horas locales de Ibiza. Entrega conjunta de las seis categorías en Sant Rafel. El calendario deportivo no reserva actos después de cada final.',
        '',
        '## Resultado',
        '',
        '| Hora del acto | Calendario deportivo | Montaje desde | Llegada límite |',
        '|---|---|---:|---:|',
    ]
    for c in (1200,1230):
        outcome='Sin calendario completo verificado' if not found[c] else f'{len(found[c])} calendarios completos verificados'
        out.append(f'| {clock(c)} | {outcome} | {clock(c-120)} | {clock(c-15)} |')
    out.extend([
        '',
        'El máximo de tres partidos al día por equipo se aplica a todas las trayectorias posibles, incluidas las eliminatorias. Los calendarios anteriores auditados alcanzan cuatro partidos en alguna trayectoria, por lo que sirven como semillas de búsqueda. El registro distingue INFEASIBLE en los modelos ensayados de UNKNOWN al terminar el tiempo de cálculo.',
        '',
        '## Por qué ninguna hora resuelve el límite deportivo',
        '',
        'Cada uno de los seis equipos de Infantil B tiene cinco partidos de grupo. Cualquiera puede clasificarse para semifinales y sumar un séptimo encuentro en la final o en el tercer puesto. Con un máximo de tres el 28 y tres el 29, los seis necesitan jugar al menos una vez el 27. Eso exige tres partidos de Infantil B el primer día. El grupo B puede estar en una sede distinta del A, pero juega en una sola sede con un campo F11. La ventana 15:00–17:00 dura 120 minutos y tres partidos requieren al menos 129, aun sin margen operativo. Con turnos de 50 minutos hacen falta 150 minutos. El certificado de OR-Tools confirma este conflicto incluso retirando las reglas de la ceremonia.',
        '',
        'Como referencia para decidir, ampliar el 27 a las 17:30 permitiría esos tres turnos F11 de 50 minutos. Autorizar dos sedes para Infantil B ese día también eliminaría este bloqueo de capacidad. Cada cambio necesitaría autorización y una nueva validación de los 146 partidos. No se aplicó ninguno al calendario.',
        '',
        '## Presupuesto de llegada',
        '',
        'El fin reservado del partido ya incluye el margen de penaltis. Se ensayaron 8 minutos en todos los cruces eliminatorios y 12 en las finales. A partir de ese fin se presupuestan 15 minutos de contingencia adicional y 25 de duchas. Desde otra sede se añaden 10 para embarcar, 20–25 de ruta estimada en autobús, 10 de tráfico y 5 de desembarque. En Sant Rafel se asignan 5 minutos de recorrido a pie. En ambos casos se exige llegar 15 minutos antes del acto.',
        '',
        '| Origen | Último fin reservado para acto 20:00 | Último fin reservado para acto 20:30 |',
        '|---|---:|---:|',
    ])
    for v,name in VENUES.items():
        out.append(f'| {name} | {clock(timing(1200,v)["latest_end"])} | {clock(timing(1230,v)["latest_end"])} |')
    out.extend([
        '',
        'Si el acto empieza a las 20:00, recepción objetivo entre las 19:15 y las 19:45. Si empieza a las 20:30, entre las 19:45 y las 20:15. El Excel calcula por sede la hora límite de embarque y de salida. Los equipos con jornada cerrada con antelación pueden salir desde sus alojamientos al inicio de la recepción. Los últimos partidos alimentan la segunda oleada. Hay que validar el número de autobuses, los alojamientos y la capacidad de desembarque para convertir las ventanas en servicios confirmados.',
        '',
        '## Montaje y disponibilidad',
        '',
        'Sant Rafel debe terminar sus partidos antes de las 17:45 para acto a las 20:00, o antes de las 18:15 para acto a las 20:30. Los 15 minutos siguientes permiten despejar el campo. El montaje entra a las 18:00 o 18:30 y dispone de 75 minutos hasta la apertura de la recepción. La comprobación de fútbol y montaje corresponde al modelo. La ficha pública confirma el recinto municipal. No se encontró una agenda de reservas del campo de fútbol que confirme el permiso para el 29, ni un servicio público de consulta para este uso. El anuncio de Sporttia identifica las pistas de tenis de Sant Rafel entre sus instalaciones y no el campo de fútbol.',
        '',
        'La confirmación pendiente debe cubrir acceso exclusivo al terreno, zonas de vestuarios, iluminación, sonido y espacio de llegada de autocares. El teléfono publicado del complejo es **971 198 028**. La ordenanza remite a la Oficina de Atención al Ciudadano y la sede electrónica para solicitudes de uso.',
        '',
        *[f'- [{name}]({link})' for name,link in SOURCES],
        '',
        '[Excel con límites de llegada, auditoría y pruebas](Clausura-Sant-Rafel.xlsx) · [Registro de OR-Tools](ejecuciones.json)',
    ])
    if found[1230] and not found[1200]:
        out.insert(4,'La opción de las 20:30 es la única verificada en esta búsqueda y deja 30 minutos adicionales al transporte y al montaje.')
    (a.destino/'informe.md').write_text('\n'.join(out)+'\n')
    (a.destino/'ejecuciones.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
    print({clock(c):len(found[c]) for c in (1200,1230)})

if __name__=='__main__':
    main()
