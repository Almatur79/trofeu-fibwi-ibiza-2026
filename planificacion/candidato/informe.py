"""Audita huecos físicos y exporta las alternativas verificadas de calentamiento."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from optimizar import sporting_data,VENUES,block,F11
from deporte import clock
from verificar import verify,save_calendar
from llegadas import examine
from openpyxl import Workbook,load_workbook
from verificar import format_book

def gaps(sol):
    _,matches,*_=sporting_data()
    channels=defaultdict(list)
    for i,(start,w,v,p) in sol['partidos'].items():
        for lane in (1,2) if not p else (p,):
            match=matches[i]
            duration=block(match,sol['ajustes'])
            if sol['ajustes'].get('use_group_margin') and match['phase']=='group':
                duration=max(duration-sol['ajustes']['warmup'],43 if match['category_id'] in F11 else 39)
            channels[v,lane].append((start,start+duration,i))
    found=defaultdict(set)
    for (v,lane),timeline in channels.items():
        timeline.sort()
        for (start,end,i),(next_start,_,j) in zip(timeline,timeline[1:]):
            if start//1440==next_start//1440:
                found[v,i,j,end,next_start].add(lane)
    return found

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('pruebas',type=Path)
    parser.add_argument('entrega',type=Path)
    a=parser.parse_args()
    base=json.loads(a.base.read_text())
    a.entrega.mkdir(parents=True,exist_ok=True)
    old=gaps(base)
    totals={n:sum(next_start-end<n for v,i,j,end,next_start in old) for n in (1,5,10)}
    lines=[
        '# Calentamiento entre partidos · alternativa 2',
        '',
        f'El Excel original tiene {len(old)} transiciones entre partidos del mismo día que comparten campo. En {totals[1]} el siguiente partido empieza al terminar el bloque reservado del anterior. Hay {totals[5]} transiciones con menos de cinco minutos y {totals[10]} con menos de diez.',
        '',
        'El modelo principal exige el hueco después del fin reservado, que ya incluye los penaltis. En las sedes mixtas un partido F11 bloquea ambas mitades. Las pruebas mantienen el turno completo de descanso antes del calentamiento, además de la protección de CD Génova. Se prueban primero los cierres vigentes y después se ensayan ampliaciones como propuestas. El modelo alternativo utiliza parte del margen ordinario en los partidos de grupo para calentar. Mantiene íntegro el margen de las eliminatorias y finales.',
        '',
        '[Auditoría detallada del Excel original](Auditoria-huecos.xlsx)',
        '',
        '| Calentamiento | Pruebas | Calendario completo |',
        '|---:|---|---|',
    ]
    runs={}
    valid=defaultdict(list)
    for path in sorted(a.pruebas.glob('*.json')):
        sol=json.loads(path.read_text())
        runs[path.stem]={k:v for k,v in sol.items() if k!='partidos'}
        if 'partidos' not in sol:
            continue
        n=sol['ajustes']['warmup']
        result=verify(sol)
        assert len(sol['partidos'])==146 and result[-1]['Máximo diario por equipo']==3
        assert min(e-s for _,_,_,s,e in gaps(sol))>=n
        ceremony=[]
        for c in (1200,1230):
            checks,_=examine(sol,c)
            if not (checks['llegadas_incumplen'] or checks['montaje_incumple']):
                ceremony.append(clock(c))
        assert clock(sol['ajustes']['ceremony']) in ceremony
        valid[n].append((sol,result,ceremony))
    for n in (5,10):
        count=defaultdict(int)
        for run in runs.values():
            if run['ajustes']['warmup']==n:
                count[run['estado']]+=1
        stats=', '.join(f'{v} {k}' for k,v in sorted(count.items()))
        name='Sin calendario completo verificado'
        if valid[n]:
            sol,result,ceremony=min(valid[n],key=lambda x:((x[0]['ajustes']['close28']>1140 or x[0]['ajustes']['close29']>1080),x[0]['ajustes'].get('use_group_margin',False),x[1][-1]['Viajes día 29 en la simulación'],x[1][-1]['Espera extra en sede simulada (min-equipo)']))
            book=a.entrega/f'calentamiento-{n}min.xlsx'
            save_calendar(sol,result,book)
            wb=load_workbook(book)
            ws=wb.create_sheet('Huecos para calentar')
            ws.append(['Día','Sede','Mitad o campo','Partido previo','Siguiente partido','Campo libre desde','Siguiente inicio','Minutos libres'])
            for (v,i,j,s,e),lanes in sorted(gaps(sol).items(),key=lambda z:(z[0][3],z[0][0])):
                ws.append([27+s//1440,VENUES[v],', '.join(map(str,sorted(lanes))),i,j,clock(s),clock(e),e-s])
            ws.freeze_panes='A2'
            ws.auto_filter.ref=ws.dimensions
            for col,width in zip('ABCDEFGH',(10,20,20,30,30,24,20,18)):
                ws.column_dimensions[col].width=width
            wb.save(book)
            (a.entrega/f'calentamiento-{n}min.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
            name=f'[Viable]({book.name}), clausura a las '+ ' o '.join(ceremony)
            name+=f' · fin del 28 {result[-1]["Último fin día 28"]}, fin del 29 {result[-1]["Último fin día 29"]}'
            if n==5:
                transitions=gaps(sol)
                at_least_ten=sum(e-s>=10 for _,_,_,s,e in transitions)
                name+=f' · {at_least_ten} de {len(transitions)} transiciones tienen al menos 10 minutos'

            if sol['ajustes'].get('use_group_margin'):
                name+=' · utiliza parte del margen de los partidos de grupo'
        lines.append(f'| {n} min | {stats} | {name} |')
    lines.extend(['','Los cinco minutos adicionales al bloque reservado son inviables en el modelo completo con cierres a las 19:00 y 18:00. Esto descarta también diez minutos adicionales en esas mismas franjas. Las pruebas que permitieron usar el margen de grupos o ampliar la jornada se detallan en el registro. Los horarios de un calendario ampliado son propuestas de estudio.',
        '',
        'El hueco se mide entre partidos consecutivos que comparten campo. El acceso para calentar antes del primer partido de cada campo debe coordinarse con la instalación.',
        '',
        'INFEASIBLE se aplica a la configuración indicada. UNKNOWN identifica una búsqueda que agotó su tiempo sin resolver la viabilidad. El recálculo mantiene la alternativa 2 original como referencia.'])
    wb=Workbook()
    ws=wb.active
    ws.title='Huecos originales por campo'
    ws.append(['Día','Sede','Mitad o campo','Partido previo','Siguiente partido','Fin reservado previo','Siguiente inicio','Minutos libres','Alcanza 5 min','Alcanza 10 min'])
    for (v,i,j,s,e),lanes in sorted(old.items(),key=lambda z:(z[0][3],z[0][0])):
        ws.append([27+s//1440,VENUES[v],', '.join(map(str,sorted(lanes))),i,j,clock(s),clock(e),e-s,e-s>=5,e-s>=10])
    format_book(wb)
    wb.save(a.entrega/'Auditoria-huecos.xlsx')
    audit=load_workbook(a.entrega/'Auditoria-huecos.xlsx',read_only=True)
    assert audit.active.max_row==len(old)+1
    audit.close()
    (a.entrega/'informe.md').write_text('\n'.join(lines)+'\n')
    (a.entrega/'ejecuciones.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2))
    print(totals,{n:len(v) for n,v in valid.items()})

if __name__=='__main__':
    main()
