"""Bounded XLSX reader for private roster previews; never persists files."""
from io import BytesIO
from zipfile import ZipFile
from openpyxl import load_workbook

def read_roster_workbook(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= 2*1024*1024:
        raise ValueError('Archivo inválido o demasiado grande')
    with ZipFile(BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)>200 or sum(e.file_size for e in entries)>16*1024*1024:
            raise ValueError('Archivo comprimido demasiado grande')
        if any(e.flag_bits & 1 for e in entries):
            raise ValueError('Archivo cifrado no admitido')
        if any('vbaproject' in e.filename.lower() for e in entries):
            raise ValueError('Macros no admitidas')
    book=load_workbook(BytesIO(raw),read_only=True,data_only=False,keep_links=False)
    try:
        result={}
        for name in ('Jugadores','Entrenadores'):
            if name not in book.sheetnames:
                raise ValueError('Falta hoja '+name)
            sheet=book[name]
            if not sheet.max_row or sheet.max_row>1001 or sheet.max_column!=4:
                raise ValueError('Dimensiones incorrectas: '+name)
            rows=[]
            for cells in sheet.iter_rows(min_row=1,max_row=sheet.max_row,min_col=1,max_col=4):
                row=[]
                for cell in cells:
                    if cell.data_type in ('f','e'):
                        raise ValueError('Fórmula o error en '+name)
                    value=cell.value
                    if value is not None and type(value) not in (str,int,float):
                        raise ValueError('Tipo de celda inválido')
                    row.append(value)
                rows.append(row)
            result[name]=rows
        return result
    finally:
        book.close()
