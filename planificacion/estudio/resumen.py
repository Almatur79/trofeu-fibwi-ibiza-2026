"""Verifica, compara y exporta los calendarios completos encontrados."""
import argparse
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path

from escenarios import Scenario, SCENARIOS
from deporte import load
from revisar import export, verify
from solver import length

def narrow(sol):
    _,matches,_,_=load()
    observed=Scenario(**sol['condiciones'])
    options=[]
    if not observed.genova:
        return options
    ext=[]
    for w,limit in ((3,810),(4,1080)):
        ext.append(max(0,max((t%1440+length(matches[i]['category_id'],sol['compacto'])-limit
                              for i,(t,j,_,_) in sol['partidos'].items() if w==j),default=0)))
    for a,b,d in product((False,True),repeat=3):
        if a>observed.cad or b>observed.a11 or d>observed.travel:
            continue
        alt=Scenario(a,b,d,*ext,True)
        version=dict(sol,condiciones=asdict(alt))
        try:
            stats=verify(version)[4]
        except AssertionError:
            continue
        footprint=[key for key,yes in zip('ABDEF',(a,b,d,*ext)) if yes]
        score=(len(footprint),stats['Traslados por equipo sumados (cota superior)'],
               stats['Traslados seguros en todas las trayectorias (cota inferior)'],
               stats['Pares posibles último/primer turno'],sum(ext))
        options.append((score,footprint,version,stats))
    return options

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('fuente',type=Path)
    parser.add_argument('destino',type=Path)
    args=parser.parse_args()
    args.destino.mkdir(parents=True,exist_ok=True)
    records=[]
    best={}
    broad=[]
    for file in sorted(args.fuente.glob('*.json')):
        result=json.loads(file.read_text())
        if 'estado' not in result or 'condiciones' not in result:
            continue
        trials={'ejecucion':file.stem,'estado':result['estado'],'segundos':result['segundos'],
                'condiciones':result['condiciones'],'rejilla':result['rejilla'],'partidos':len(result.get('partidos',{}))}
        records.append(trials)
        if trials['partidos']!=146 or not file.stem[0] in 'ABCDEFGH':
            continue
        code=file.stem[0]
        if file.stem in ('G-previos','G-fijo-cad-inf'):
            continue
        try:
            stats=verify(result)[4]
        except AssertionError:
            trials['verificacion']='rechazada'
            continue
        trials['verificacion']='verificada'
        if result['condiciones']['genova']:
            broad.extend(narrow(result))
        if code=='G' or result['condiciones']!=asdict(SCENARIOS[code]):
            continue
        merit=(stats['Traslados por equipo sumados (cota superior)'],stats['Pares posibles último/primer turno'])
        if code not in best or merit<best[code][0]:
            best[code]=(merit,result)
    if broad:
        score,footprint,solution,stats=min(broad,key=lambda x:x[0])
        best['G']=(score,solution)
        print('Cambios mínimos encontrados',footprint,score)
    for code,(score,sol) in sorted(best.items()):
        export(sol,code,args.destino)
        (args.destino/f'{code}-solucion.json').write_text(json.dumps(sol,ensure_ascii=False,indent=2))
    (args.destino/'ejecuciones.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
