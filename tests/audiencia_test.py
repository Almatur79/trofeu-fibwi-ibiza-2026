"""Isolated checks for audience aggregation and its storage boundary."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
import unittest
import sqlite3

from audiencia import Audience


class AudienceTest(unittest.TestCase):
    def test_counts_are_partitioned_and_do_not_store_addresses(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'audiencia.sqlite'
            store=Audience(path)
            today=datetime(2026,12,27,10,tzinfo=timezone.utc)
            now=today.timestamp()
            visit={'visitor':'a'*32,'page':'home','device':'mobile','language':'es','ip':'192.0.2.19'}
            self.assertTrue(store.track('demo',visit,now))
            self.assertTrue(store.track('demo',visit,now))
            self.assertTrue(store.track('technical',visit,now))
            self.assertTrue(store.track('public',{**visit,'visitor':'b'*32,'page':'active'},now+60))
            self.assertFalse(store.track('public',{**visit,'visitor':'192.0.2.19'},now))
            output=store.report(today,today+timedelta(days=1),'all',now+60)
            self.assertEqual((output['visits'],output['unique'],output['active'],output['peak']),(2,2,3,3))
            self.assertEqual(output['days'],{'2026-12-27':2})
            self.assertEqual(output['channels'],{'demo':1,'technical':1})
            self.assertEqual(store.report(today,today+timedelta(days=1),'demo',now)['visits'],1)
            with sqlite3.connect(path) as db:
                rows=list(db.execute('select * from audience'))
            self.assertNotIn('192.0.2.19',repr(rows))
            self.assertNotIn('a'*32,repr(rows))
            self.assertEqual(store.report(today,today+timedelta(days=1),'all',now+32*86400)['unique'],0)

    def test_reports_require_bounded_dates_and_recognized_channel(self):
        with tempfile.TemporaryDirectory() as folder:
            store=Audience(Path(folder)/'audiencia.sqlite')
            start=datetime(2026,12,27,tzinfo=timezone.utc)
            with self.assertRaises(ValueError):
                store.report(start,start+timedelta(days=50),'all',start.timestamp())
            with self.assertRaises(ValueError):
                store.report(start,start+timedelta(days=1),'other',start.timestamp())


if __name__=='__main__':
    unittest.main()
