from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time
import sqlite3
import unittest
from audiencia_agregada import AggregateBuffer,RECEIPT_SECONDS,RETRY_SECONDS
from audiencia_agregada_store import SQLiteAggregateStore


class DurableAggregateTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'audience.sqlite'
        self.store=SQLiteAggregateStore(self.path)
        self.now=time()
        self.start=datetime.fromtimestamp(self.now,timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
        self.end=self.start+timedelta(days=1)

    def make_batch(self,count=10,channel='public',stamp=None):
        buf=AggregateBuffer()
        for _ in range(count):
            self.assertTrue(buf.track(channel,{'page':'matches','device':'mobile'},self.now if stamp is None else stamp))
        return replace(buf.snapshot(),created_at=self.now)

    def report(self,channel='public',now=None):
        return self.store.report(self.start,self.end,channel,self.now if now is None else now)

    def test_persistence_restart_and_retry(self):
        batch=self.make_batch(100)
        self.assertEqual(self.store.apply(batch,self.now),'applied')
        # Simulate lost success reply and a restart of the storage adapter.
        self.store=SQLiteAggregateStore(self.path)
        self.assertEqual(self.store.apply(batch,self.now+1),'already')
        self.assertEqual(self.report()['visits'],100)
        self.assertEqual(self.report()['pages'],{'matches':100})
        self.assertEqual(self.report()['devices'],{'mobile':100})
        self.assertEqual(self.store.apply(self.make_batch(20),self.now),'applied')
        self.assertEqual(self.report()['visits'],120)

    def test_failed_write_rolls_back_receipt_and_counts(self):
        batch=self.make_batch(7)
        with self.store.connect() as db:
            db.execute("""CREATE TRIGGER broken BEFORE INSERT ON audience_marginals
                        WHEN NEW.kind='hour' BEGIN SELECT RAISE(ABORT,'forced error'); END""")
        with self.assertRaises(sqlite3.IntegrityError): self.store.apply(batch,self.now)
        self.assertEqual(self.report()['visits'],0)
        with self.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM audience_receipts').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM audience_marginals').fetchone()[0],0)
            db.execute('DROP TRIGGER broken')
        self.assertEqual(self.store.apply(batch,self.now),'applied')
        self.assertEqual(self.report()['visits'],7)

    def test_channel_isolation_and_no_identifier_columns(self):
        for channel in ('demo','technical','public'):
            self.assertEqual(self.store.apply(self.make_batch(4,channel),self.now),'applied')
        self.assertEqual(self.report()['visits'],4)
        self.assertEqual(self.report('demo')['visits'],4)
        with self.store.connect() as db:
            cols={r[1] for r in db.execute('PRAGMA table_info(audience_marginals)')}
            self.assertEqual(cols,{'channel','kind','period','label','visits'})
        for name in ('unique','active','peak','geography'): self.assertIsNone(self.report()[name])

    def test_old_retry_cannot_reinsert_after_receipt_pruned(self):
        batch=self.make_batch(3)
        self.assertEqual(self.store.apply(batch,self.now),'applied')
        self.store.cleanup(self.now+RECEIPT_SECONDS+1)
        self.assertEqual(self.store.apply(batch,self.now+RECEIPT_SECONDS+1),'expired')
        self.assertEqual(self.report(now=self.now+RECEIPT_SECONDS+1)['visits'],3)
        self.assertGreater(RECEIPT_SECONDS,RETRY_SECONDS)

    def test_retention_even_before_cleanup(self):
        self.store.apply(self.make_batch(8),self.now)
        later=self.now+31*86400
        self.assertEqual(self.report(now=later)['visits'],0)
        self.store.cleanup(later)
        with self.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM audience_marginals').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM audience_receipts').fetchone()[0],0)

if __name__=='__main__':unittest.main()
