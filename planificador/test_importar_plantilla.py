import unittest
from io import BytesIO
from openpyxl import Workbook
from importar_plantilla import preview

def fixture(rows, team="Equipo ficticio", category="Sub9"):
    w=Workbook()
    s=w.active
    s.title="Plantilla"
    s["B2"]=team
    s["B3"]=category
    for i,v in enumerate(["Dorsal","Nombre","Apellidos","Función"],1):
        s.cell(5,i,v)
    for i,row in enumerate(rows,6):
        for j,v in enumerate(row,1):
            s.cell(i,j,v)
    b=BytesIO()
    w.save(b)
    w.close()
    return b.getvalue()

class ImportTests(unittest.TestCase):
    def check(self,rows):
        return preview(fixture(rows),"Equipo ficticio","Sub9")
    def test_valid(self):
        r=self.check([(7,"Ana","Ejemplo","Jugador"),(None,"Luis","Prueba","Entrenador")])
        self.assertTrue(r["valid"])
        self.assertEqual(len(r["rows"]),2)
    def test_duplicate_number(self):
        r=self.check([(7,"Ana","Ejemplo","Jugador"),(7,"Luis","Prueba","Jugador")])
        self.assertFalse(r["valid"])
        self.assertEqual(r["rows"],[])
    def test_formula(self):
        self.assertFalse(self.check([(7,"=1+1","Ejemplo","Jugador")])["valid"])
    def test_staff_number(self):
        self.assertFalse(self.check([(7,"Ana","Ejemplo","Jugador"),(8,"Luis","Prueba","Delegado")])["valid"])
    def test_wrong_team(self):
        with self.assertRaises(ValueError):
            preview(fixture([(7,"Ana","Ejemplo","Jugador")]),"Otro equipo","Sub9")
    def test_invalid_file(self):
        with self.assertRaises(ValueError):
            preview(b"invalid","Equipo ficticio","Sub9")
    def test_duplicate_person(self):
        self.assertFalse(self.check([(7,"Ana","Ejemplo","Jugador"),(8,"ana","ejemplo","Jugador")])["valid"])
    def test_no_players(self):
        self.assertFalse(self.check([(None,"Luis","Prueba","Entrenador")])["valid"])

if __name__=="__main__":
    unittest.main()
