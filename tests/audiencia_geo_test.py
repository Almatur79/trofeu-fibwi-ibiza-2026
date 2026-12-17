"""Synthetic data only; no external requests."""
import unittest
from audiencia_geo import lookup, aggregate, UNKNOWN

class Reader:
    def __init__(self):self.calls=[]
    def get(self,ip):
        self.calls.append(ip)
        return {'country':{'iso_code':'ES'},'subdivisions':[{'names':{'en':'Balearic Islands'}}],
                'city':{'names':{'en':'Palma'}},'location':{'latitude':39.0},'ip':ip}

class TestGeo(unittest.TestCase):
    def test_lookup_and_nonpublic_addresses(self):
        reader=Reader()
        for ip in ['','192.0.2.1','10.3.4.5','127.0.0.1','224.0.0.1','8.8.8.8, 1.1.1.1','::1']:
            self.assertEqual(lookup(reader,ip),UNKNOWN)
        self.assertEqual(reader.calls,[])
        geo=lookup(reader,'8.8.8.8')
        self.assertEqual(geo,('ES','Balearic Islands','Palma'))
        self.assertNotIn('8.8.8.8',repr(geo))
    def test_small_cells_not_disclosed(self):
        out=aggregate([('ES','Balearic Islands','Palma',9),('PT','Braga','Braga',1),('ZZ','','',7)])
        self.assertEqual(out['countries'],{'ES':9,'OTHER':1,'ZZ':7})
        self.assertEqual(out['cities'],{'ES / Balearic Islands / Palma':9,'OTHER':1})
        self.assertNotIn('Braga',repr(out))
    def test_reader_failure(self):
        self.assertEqual(lookup(None,'8.8.8.8'),UNKNOWN)
