"""Bounded XLSX reader for private roster previews; never persists files."""
from io import BytesIO
from zipfile import ZipFile
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

HEADERS = ('team_id', 'category_id', 'full_name')
SHEETS = {'Jugadores': 'shirt_number', 'Entrenadores': 'role'}

def roster_template():
    book = Workbook()
    book.remove(book.active)
    for name, field in SHEETS.items():
        sheet = book.create_sheet(name)
        sheet.append((*HEADERS, field))
        sheet.freeze_panes = 'A2'
        for column, width in zip('ABCD', (20, 20, 42, 24)):
            sheet.column_dimensions[column].width = width
        if name == 'Jugadores':
            validation = DataValidation(type='whole', operator='between', formula1=1, formula2=99,
                                        allow_blank=True, showErrorMessage=True, error='Introduce un dorsal del 1 al 99.')
            sheet.add_data_validation(validation)
            validation.add('D2:D1001')
    with BytesIO() as raw:
        book.save(raw)
        book.close()
        return raw.getvalue()

def read_roster_workbook(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= 2*1024*1024:
        raise ValueError('Archivo inválido o demasiado grande')
    with ZipFile(BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)>200 or sum(e.file_size for e in entries)>16*1024*1024:
            raise ValueError('Archivo comprimido demasiado grande')
        if len({entry.filename for entry in entries}) != len(entries):
            raise ValueError('Archivo con entradas duplicadas')
        if any(e.flag_bits & 1 for e in entries):
            raise ValueError('Archivo cifrado no admitido')
        if any('vbaproject' in e.filename.lower() for e in entries):
            raise ValueError('Macros no admitidas')
    book=load_workbook(BytesIO(raw),read_only=True,data_only=False,keep_links=False)
    try:
        result={}
        if set(book.sheetnames)-SHEETS.keys() or len(set(book.sheetnames))!=len(book.sheetnames):
            raise ValueError('El archivo contiene hojas adicionales o duplicadas')
        for name in SHEETS:
            if name not in book.sheetnames:
                raise ValueError('Falta hoja '+name)
            sheet=book[name]
            if not sheet.max_row or sheet.max_row>1001 or sheet.max_column!=4:
                raise ValueError('Dimensiones incorrectas: '+name)
            rows=[]
            advertised_rows=sheet.max_row
            sheet.reset_dimensions()
            for number,cells in enumerate(sheet.iter_rows(min_row=1),1):
                if number>1001 or len(cells)>4:
                    raise ValueError(f'{name} · fila {number}: dimensiones incorrectas')
                row=[]
                for cell in cells:
                    if cell.data_type in ('f','e'):
                        raise ValueError(f'{name} · fila {number}: Fórmula o error')
                    value=cell.value
                    if value is not None and type(value) not in (str,int,float):
                        raise ValueError(f'{name} · fila {number}: tipo de celda inválido')
                    row.append(value)
                rows.append(row+[None]*(4-len(row)))
            if len(rows)<advertised_rows or not rows or rows[0]!=[*HEADERS,SHEETS[name]]:
                raise ValueError(f'{name} · fila 1: cabeceras o dimensiones incorrectas')
            result[name]=rows
        return result
    finally:
        book.close()
