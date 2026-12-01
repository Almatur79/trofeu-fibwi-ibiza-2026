"""Comprueba los libros y vuelve a verificar sus calendarios."""
import argparse
from pathlib import Path
from openpyxl import load_workbook
from comparar import read,verify

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directorio',type=Path)
    p=parser.parse_args().directorio
    comparison=load_workbook(p/'Comparativa-calidad.xlsx',read_only=True)
    assert comparison['Comparativa'].max_row>=20
    assert comparison['Genova y CE Cide'].max_row>30
    assert comparison['Finales'].max_row>6
    comparison.close()
    for solution in p.glob('*-solucion.json'):
        result=verify(read(solution))[-1]
        assert result['Trayectorias verificadas']==534
        assert result['Parejas CD Génova verificadas']==108
        prefix=solution.name.removesuffix('-solucion.json')
        book=load_workbook(p/f'{prefix}-calendario.xlsx',read_only=True)
        assert book['Calendario'].max_row==147 and book['Finales'].max_row==7
        assert book['Genova y CE Cide'].max_row>20
        book.close()
        print(prefix,'OK')

if __name__=='__main__':
    main()
