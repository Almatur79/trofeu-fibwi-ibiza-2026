"""Regression cases for workbook parsing and destination guards."""

from io import BytesIO
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4

from openpyxl import Workbook

import importar_calendario as tool


def workbook(*rows):
    data = Workbook()
    sheet = data.active
    sheet.title = 'Calendario general'
    sheet.append(tool.COLUMNS)
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    data.save(buffer)
    return buffer.getvalue()


class ImportTest(TestCase):
    def test_schedule_fields_and_source_ids(self):
        with patch.object(tool, 'MATCHES', {'ensayo': {}}), patch.dict(tool.VENUES, rafel='Sant Rafel'):
            with patch.object(tool, 'parse_slot', return_value=[900, 0, 'rafel', 1]) as parse:
                result = tool.read_workbook(workbook((27, '15:00', 'Sant Rafel', 1, 'ensayo')))
                self.assertEqual(result, {'ensayo': [900, 0, 'rafel', 1]})
                parse.assert_called_once_with('ensayo', 900, 'rafel', 1)

    def test_duplicate_match(self):
        row = (27, '15:00', 'Sant Rafel', 1, 'ensayo')
        with patch.object(tool, 'MATCHES', {'ensayo': {}}), patch.object(tool, 'parse_slot'):
            with self.assertRaisesRegex(ValueError, 'repetido'):
                tool.read_workbook(workbook(row, row))

    def test_formula_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Fila 2'):
            tool.read_workbook(workbook((27, '=TIME(15,0,0)', 'Sant Rafel', 1, 'ensayo')))

    def test_refuse_hosted_or_insecure_database_without_connecting(self):
        with patch.object(tool, 'connect') as connect:
            with self.assertRaisesRegex(ValueError, 'escritura local'):
                tool.stage('postgresql://db.example.supabase.co/postgres', {}, 0, uuid4(), '0'*64)
            with self.assertRaisesRegex(ValueError, 'TLS'):
                tool.stage('postgresql://db.example.supabase.co/postgres?sslmode=require',
                           {}, 0, uuid4(), '0'*64, hosted=True)
            connect.assert_not_called()


if __name__ == '__main__':
    main()
