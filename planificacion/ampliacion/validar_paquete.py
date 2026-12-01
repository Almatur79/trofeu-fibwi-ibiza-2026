"""Revalida calendarios y confirma que se pueden abrir sus libros Excel."""
import argparse
import json
from pathlib import Path
from openpyxl import load_workbook
from verificar import verify
from llegadas import examine

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directorio',type=Path)
    folder=parser.parse_args().directorio
    summary=load_workbook(folder/'Estudio-ampliacion.xlsx',read_only=True)
    assert summary['Equipos obligatorios el 27'].max_row==29
    assert summary['Comparación'].max_row==11
    summary.close()
    for path in sorted(folder.glob('*-solucion.json')):
        sol=json.loads(path.read_text())
        audit,_=examine(sol,sol['ajustes']['ceremony'])
        values=verify(sol)[-1]
        assert audit['carga_max']==3 and not audit['llegadas_incumplen'] and not audit['montaje_incumple']
        assert values['Trayectorias verificadas']==534 and values['Parejas CD Génova verificadas']==108
        prefix=path.name.removesuffix('-solucion.json')
        book=load_workbook(folder/f'{prefix}-calendario.xlsx',read_only=True)
        assert book['Calendario'].max_row==147 and book['Finales'].max_row==7
        book.close()
        print(prefix,'OK')

if __name__=='__main__':
    main()
