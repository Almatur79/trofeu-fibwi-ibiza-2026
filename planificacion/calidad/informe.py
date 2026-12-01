"""Informe reproducible de la segunda fase."""
import argparse
import json
from pathlib import Path

from comparar import read,verify,agenda

OPTIONS={
    '1830-finales12-ampliado':'18:30 · margen en las seis finales',
    'reserva-1830-viajes':'18:30 · menos traslados',
    '1830-espera':'18:27 · menor espera',
    'reserva-calidad-conjunta':'19:00 · equilibrio logístico',
    'ref-con-reservas':'45/50 min · turnos de referencia',
    'reserva8-desde-finales12':'19:00 · reserva en las 32 eliminatorias',
    'esperas':'19:00 · búsqueda individual de espera',
    'balance':'19:00 · búsqueda combinada de proximidad',
}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('destino',type=Path)
    a=parser.parse_args()
    base=read(a.base)
    metrics=json.loads((a.destino/'metricas.json').read_text())
    trials=json.loads((a.destino/'ejecuciones.json').read_text())
    chosen={code:label for code,label in OPTIONS.items() if (a.destino/f'{code}-solucion.json').exists()}
    for code in ('ref-cierre1830','ref-1945','reserva8-cierre1830','reserva8-menos-viajes'):
        if (a.destino/f'{code}-solucion.json').exists():
            chosen[code]=code
    lines=[
        '# Segunda fase de optimización · Trofeu fibwi Ibiza 2026',
        '',
        'Simulaciones internas. Horas locales de Ibiza. El escenario G y sus archivos se conservan en el directorio de estudio original.',
        '',
        '## Comparativa de calendarios verificados',
        '',
        '| Alternativa | Cierre 28 | Cierre 29 | Descanso mínimo (min) | Viajes el 29 (simulación / cota superior) | Espera extra (min-equipo) | Máximo diario | Reserva 12 min en finales | Cruces insulares el 27 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for code,label in {'G':'G original',**chosen}.items():
        v=metrics[code]
        if code!='G':
            label=f'[{label}]({code}-calendario.xlsx)'
        values=[v['Último fin día 28'],v['Último fin día 29'],v['Descanso mínimo real (min)'],
            f'{v["Viajes día 29 en la simulación"]} / {v["Cota superior viajes día 29"]}',
            v['Espera extra en sede simulada (min-equipo)'],v['Máximo diario por equipo'],
            f'{v["Finales con al menos 12 min de reserva"]}/6',v['Cruces insulares el 27']]
        lines.append('| '+label+' | '+' | '.join(map(str,values))+' |')
    lines.extend([
        '',
        'La variante con margen en las seis finales combina el fin a las 18:30 con cuatro partidos diarios como máximo. La alternativa de equilibrio logístico conserva el cierre a las 19:00 y reduce los viajes y la espera frente a G. La variante de turnos 45/50 traslada parte de la carga a la tarde del 28.',
        '',
        'La espera es el tiempo libre adicional al descanso obligatorio entre partidos consecutivos en la misma sede y sesión. Se excluyen el almuerzo y los viajes. Los viajes simulados se cuentan con un mismo criterio de clasificación y resultado en todos los calendarios. La cota superior suma el máximo de cada equipo entre sus posibles trayectorias y puede superar lo que ocurriría en un solo torneo.',
        '',
        '## Resultados de las pruebas',
        '',
        '- Se ensayaron los turnos de 45/50 minutos con el día 28 hasta las 19:45 y las 20:00. Los resultados se registran con el alcance del vecindario de búsqueda. Un estado UNKNOWN deja la cuestión abierta.',
        '- Se ensayaron cierres a las 18:30 y 18:00. El cierre incluye el fin reservado del último partido, sea final, tercer puesto o consolación. La ampliación usada en las pruebas es una hipótesis de estudio.',
        '- Las alternativas con reserva individual añaden hasta 12 minutos por partido usando espacio comprobado en el campo, margen hasta el próximo partido y protección de CD Génova. Una tanda que exceda la reserva asignada requiere un protocolo de contingencia.',
        '- La proximidad al CF Sant Rafel se mide por promedio de tiempo estimado desde la sede de Sant Rafel a las sedes de sus posibles encuentros. Es una aproximación de planificación, no una medición de tráfico.',
        '- Las variantes de carga fijan o penalizan el máximo de cuatro partidos en las trayectorias completas. Las variantes de espera y sedes prueban esas mejoras por separado. La rotación, CE Cide, CD Génova, la compatibilidad de formatos, las sedes permitidas para finales y la pausa global siempre se verifican.',
        '',
        '| Prueba | Estado CP-SAT | Turnos F7/F8 y F11 | Reserva pedida | Límite 28 | Límite 29 |',
        '|---|---|---|---|---|---|',
    ])
    for code,t in trials.items():
        s=t['ajustes']
        label=f'{s["penalties"]} min en eliminatorias / {s.get("final_penalties",0)} mínimos en finales'
        if s.get('reserve_by_match'):
            label='Reserva individual hasta 12 min'
        def time(n):
            return f'{n//60:02}:{n%60:02}'
        lines.append(f'| {code} | {t["estado"]} | {s["turns"][0]}/{s["turns"][1]} | {label} | {time(s["close28"])} | {time(s["close29"])} |')
    lines.extend([
        '',
        '## Agendas protegidas y finales',
        '',
        'El libro [Comparativa-calidad.xlsx](Comparativa-calidad.xlsx) contiene la agenda confirmada y todos los cruces posibles de CD Génova Cadete, CD Génova Sub-11 y CE Cide, además de las seis finales de cada variante verificada. Las siguientes tablas muestran G y las dos alternativas principales.',
    ])
    for code in ('G','1830-finales12-ampliado','reserva-calidad-conjunta','ref-con-reservas'):
        sol=base if code=='G' else read(a.destino/f'{code}-solucion.json')
        context=verify(sol)
        _,matches,teams,possible,_,_=context
        _,rows=agenda(sol,context)
        lines.extend(['',f'### {code}', '', '| Final | Inicio y fin reservado | Sede |', '|---|---|---|'])
        for r in rows:
            if r[7]=='Final':
                lines.append(f'| {r[6]} | {r[1]}–{r[3]} | {r[4]} |')
        for tid in ('cad-02','u11-02','u11-03'):
            lines.extend(['',f'#### {teams[tid]["name"]} · {teams[tid]["category_id"]}','',
                '| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |','|---|---|---|---|---|'])
            for r in rows:
                m=matches[r[-1]]
                if tid not in possible[r[-1]]:
                    continue
                actual=tid in (m['home_team_id'],m['away_team_id'])
                lines.append(f'| {r[0]} | {r[1]}–{r[3]} | {r[4]} | {r[8]} – {r[9]} | {"Confirmada" if actual else r[7]+" posible"} |')
    (a.destino/'informe.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    main()
