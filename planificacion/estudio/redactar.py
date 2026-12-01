"""Informe comparativo para la organización."""
import json
import sys
from pathlib import Path

from deporte import clock
from deporte import VENUES,load
from solver import length

def main(folder):
    folder=Path(folder)
    g=json.loads((folder/'G-solucion.json').read_text())
    counts=json.loads((folder/'G-validacion.json').read_text())
    data,matches,_,_=load()
    s=g['condiciones']
    changes=' + '.join(key for key,yes in zip('ABDEF',(s['cad'],s['a11'],s['travel'],s['morning'],s['afternoon'])) if yes)
    status={
        'A':('Dos sedes para eliminatorias Cadete','Sin calendario verificado con las búsquedas realizadas.','Coordinar eliminatorias en dos sedes y revisar viajes entre fases.'),
        'B':('Separar los grupos Sub-11','Sin calendario verificado. La variante regular inicial con traslado fijo de 45 minutos se probó inviable.','Un campo base distinto por grupo. Puede requerir traslado al cuadro final.'),
        'C':('A y B','Sin calendario verificado con las búsquedas realizadas.','Combina los dos repartos de responsabilidad y sus posibles traslados.'),
        'D':('Excepciones de sede solo el 29','Sin calendario verificado con las búsquedas realizadas.','Los cambios de sede dependen de la clasificación. Requiere plan de citación y transporte.'),
        'E':('Solo mañana del 29 hasta las 14:00','Inviable con turnos 42/44 y 45/50 según la cota exacta. La relajación a tiempo de juego sin margen deja abierta la cuestión.','Reduce en 30 minutos la pausa prevista del 29.'),
        'F':('Solo tarde del 29 hasta las 19:00','Inviable con turnos 45/50 según la cota exacta. Con 42/44 no se encontró un calendario completo.','Permite finales más tarde sin acortar la pausa.'),
        'H':('Retirar solo la protección conjunta de CD Génova','Sin calendario completo verificado. Un subproblema de Cadete, Infantil y Sub-11 fue factible.','Solo diagnóstico. La coordinación conjunta de CD Génova quedaría desprotegida.'),
    }
    calendar_files={p.stem[0] for p in folder.glob('*-solucion.json')}
    lines=[
        '# Estudio comparativo A–H · Trofeu fibwi Ibiza 2026',
        '',
        '**Simulaciones internas. Cambios pendientes de decisión de la organización.**',
        '',
        '## Resultado por escenario',
        '',
        '| Escenario | Cambio ensayado | Ejecución y resultado | Traslados | Consecuencia |',
        '|---|---|---|---|---|',
    ]
    for key in 'ABCDEFGH':
        if key=='G':
            travel=counts['Traslados en una clasificación simulada coherente']
            low=counts['Traslados seguros en todas las trayectorias (cota inferior)']
            high=counts['Traslados por equipo sumados (cota superior)']
            lines.append(f'| G | {changes} | **Viable en el modelo completo:** 146 partidos, calendario verificado. | {travel} en la simulación. Cotas conservadoras {low}–{high}. | Conserva las seis finales, CD Génova, CE Cide y la pausa de mediodía. |')
        else:
            change,result,impact=status[key]
            if key in calendar_files:
                verified=json.loads((folder/f'{key}-validacion.json').read_text())
                result=f'**Viable en el modelo completo.** [Excel]({key}-calendario.xlsx).'
                travel=verified['Traslados en una clasificación simulada coherente']
                low=verified['Traslados seguros en todas las trayectorias (cota inferior)']
                high=verified['Traslados por equipo sumados (cota superior)']
                moves=f'{travel} en la simulación. Cotas {low}–{high}.'
            else:
                moves='Sin calendario completo para medir.'
            lines.append(f'| {key} | {change} | {result} | {moves} | {impact} |')
    lines.extend([
        '',
        '## Recomendación',
        '',
        f'La mejor alternativa protegida comprobada es **{changes}**. Se ordenaron los calendarios verificados por número de cambios, exposición a traslados, casos posibles de último turno de mañana y primero de tarde y minutos añadidos. Las cotas de transporte suman mínimos y máximos por equipo entre sus posibles trayectorias. La simulación utiliza un orden reproducible de clasificación con victoria del local en cada semifinal.',
        '',
        f'La mañana del día 29 termina como máximo a las {clock(810+s["morning"])} y la tarde a las {clock(1080+s["afternoon"])}. La pausa global real es de {counts["Pausa común global 28 diciembre (min)"]} minutos el 28 y {counts["Pausa común global 29 diciembre (min)"]} minutos el 29.',
        '',
        f'Hay {counts["Pares posibles último/primer turno"]} combinaciones posibles de último/primer turno alrededor de mediodía. El máximo observado por equipo y día es {counts["Partidos por equipo en un día (máximo observado)"]} partidos. Se han verificado {counts["Trayectorias"]} trayectorias y {counts["Pares CD Génova comprobados"]} pares de partidos de CD Génova. El modelo no limita a tres partidos diarios.',
        '',
        'La recomendación queda limitada a las alternativas verificadas. El registro conserva las pruebas con una sola modificación, las combinaciones y las búsquedas guiadas. UNKNOWN indica una búsqueda no resuelta. INFEASIBLE se refiere al modelo concreto ensayado.',
        '',
        '## Seis finales del escenario G · 29 de diciembre',
        '',
        '| Categoría | Inicio | Fin de franja | Sede |',
        '|---|---:|---:|---|',
    ])
    categories={c['id']:c['name'] for c in data['categories']}
    for i,(t,w,v,p) in sorted(g['partidos'].items(),key=lambda z:z[1]):
        m=matches[i]
        if m['phase']=='final':
            lines.append(f'| {categories[m["category_id"]]} | {clock(t)} | {clock(t+length(m["category_id"],g["compacto"]))} | {VENUES[v]} |')
    lines.extend([
        '',
        '## Auditoría de reglas y márgenes',
        '',
        '- Se mantuvieron los 146 partidos, 51 equipos y 6 categorías de la foto deportiva. Los partidos de grupos usan nombres reales. Los cruces muestran puesto, ganador o perdedor de origen y se desglosan por equipo como participación posible.',
        '- Se reservaron ambas mitades de cada instalación mixta para fútbol 11 y una mitad para fútbol 7/8. Se incorporó Can Cantó y se verificó la rotación entre jornadas para cada categoría o grupo autorizado.',
        '- Los turnos compactos reservan 42 min para F7/F8 y 44 min para F11. Quedan 3 y 1 minutos frente al tiempo reglamentario. El descanso libre siempre cubre un turno completo. Son márgenes ajustados para retrasos y tandas largas. El libro refleja el fin de juego y el fin de franja por separado.',
        '- Los márgenes por carretera son estimaciones de 15–30 minutos según par de sedes más 15 minutos de citación. El verificador aplica el mayor entre el descanso de un turno y el margen intersede, ambos desde el fin de franja. Los trayectos de autobús y el protocolo para tandas prolongadas requieren confirmación antes de usar el calendario.',
        '- Las seis finales se juegan por la tarde en Es Putxet, Sant Antoni o Sant Josep. El bloqueo de CE Cide se comprueba para cualquier puesto de grupo y resultado de semifinal.',
        '- Jugar entre clubes de Ibiza y Mallorca el 27, el campo preferido para A/B, la cercanía a Sant Rafel y la pausa de cada equipo al mediodía son preferencias. No condicionaron la prueba inicial de factibilidad.',
        '',
        '[Calendario G con cuatro vistas](G-calendario.xlsx) · [Validación G](G-validacion.json) · [Registro de ejecuciones](ejecuciones.json)',
    ])
    (folder/'estudio.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    main(sys.argv[1])
