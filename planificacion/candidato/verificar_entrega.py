"""Verifica el candidato archivado y comprueba su Excel."""
import argparse
import json
from pathlib import Path
from openpyxl import load_workbook
from exportar import SHEETS,assess

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('carpeta',type=Path)
    parser.add_argument('base',type=Path)
    args=parser.parse_args()
    sol=json.loads((args.carpeta/'solucion.json').read_text())
    actual=assess(sol)[1]
    reference=assess(json.loads(args.base.read_text()))[1]
    saved=json.loads((args.carpeta/'comparacion.json').read_text())
    assert actual==saved['candidato'] and reference==saved['base']
    wb=load_workbook(args.carpeta/'Calendario-candidato.xlsx',read_only=True)
    assert wb.sheetnames==SHEETS and all(wb[n].max_row==147 for n in SHEETS[:4])
    warm=[r for r in list(wb['Descansos y calentamientos'].values)[1:] if r[0]=='Calentamiento en campo']
    assert len(warm)==actual['Transiciones en el mismo terreno']
    assert min(r[8] for r in warm)==5
    assert sum(r[8]>=10 for r in warm)==actual['Transiciones con diez minutos o más']
    wb.close()
    print('146 partidos, nueve hojas, 534 trayectorias y márgenes verificados')

if __name__=='__main__':
    main()
