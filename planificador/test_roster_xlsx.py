import unittest
from io import BytesIO
from openpyxl import Workbook
from zipfile import ZipFile
from roster_xlsx import read_roster_workbook, roster_template

def fixture(formula=False, missing=False):
    book=Workbook()
    sheet=book.active
    sheet.title='Jugadores'
    sheet.append(['team_id','category_id','full_name','shirt_number'])
    sheet.append(['u9-01','u9','Jugador ficticio','=1+1' if formula else 7])
    if not missing:
        book.create_sheet('Entrenadores').append(['team_id','category_id','full_name','role'])
    stream=BytesIO()
    book.save(stream)
    book.close()
    return stream.getvalue()

class RosterReaderTests(unittest.TestCase):
    def test_valid(self):
        result=read_roster_workbook(fixture())
        self.assertEqual(result['Jugadores'][1][3],7)
        self.assertEqual(len(result['Entrenadores']),1)
    def test_formula(self):
        with self.assertRaisesRegex(ValueError,'Fórmula'):
            read_roster_workbook(fixture(formula=True))
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,'Falta hoja'):
            read_roster_workbook(fixture(missing=True))
    def test_downloadable_template_round_trip(self):
        self.assertEqual(read_roster_workbook(roster_template()), {
            'Jugadores': [['team_id','category_id','full_name','shirt_number']],
            'Entrenadores': [['team_id','category_id','full_name','role']],
        })

    def test_formula_outside_forged_dimensions_is_rejected(self):
        stream=BytesIO()
        with ZipFile(BytesIO(fixture(formula=True))) as source, ZipFile(stream,'w') as target:
            for name in source.namelist():
                raw=source.read(name)
                if name=='xl/worksheets/sheet1.xml':
                    raw=raw.replace(b'ref="A1:D2"', b'ref="A1:D1"')
                target.writestr(name,raw)
        with self.assertRaisesRegex(ValueError,'Jugadores · fila 2: Fórmula'):
            read_roster_workbook(stream.getvalue())

    def test_unexpected_sheet_is_rejected(self):
        from openpyxl import load_workbook
        book=load_workbook(BytesIO(fixture()))
        book.create_sheet('Oculta')['A1']='=1+1'
        stream=BytesIO()
        book.save(stream)
        book.close()
        with self.assertRaisesRegex(ValueError,'hojas adicionales'):
            read_roster_workbook(stream.getvalue())

    def test_size(self):
        with self.assertRaises(ValueError):
            read_roster_workbook(b'x'*(2*1024*1024+1))

if __name__=='__main__':
    unittest.main()
