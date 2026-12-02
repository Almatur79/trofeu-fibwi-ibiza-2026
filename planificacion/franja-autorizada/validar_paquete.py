"""Revalida los tres calendarios de 146 partidos y la comparativa."""
import argparse
import json
from pathlib import Path

from openpyxl import load_workbook
from exportar import verified

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directorio',type=Path)
    folder=parser.parse_args().directorio
    files=sorted(folder.glob('[123]-*.json'))
    assert len(files)==3
    for p in files:
        context,closures=verified(json.loads(p.read_text()))
        assert context[-1]['Trayectorias verificadas']==534
        assert context[-1]['Parejas CD Génova verificadas']==108
        wb=load_workbook(p.with_suffix('.xlsx'),read_only=True)
        assert wb['Calendario'].max_row==147 and wb['Finales'].max_row==7
        wb.close()
        print(p.stem,'OK',sorted(closures))
    wb=load_workbook(folder/'Comparativa.xlsx',read_only=True)
    assert wb['Fuera de Ibiza el 27'].max_row>30
    assert wb['Llegadas a Sant Rafel'].max_row>150
    wb.close()

if __name__=='__main__':
    main()
