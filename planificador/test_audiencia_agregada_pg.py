"""PostgreSQL certification; accepts only the disposable loopback fixture."""
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
from time import time
import os
import unittest
import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from audiencia_agregada import AggregateBuffer,RECEIPT_SECONDS
from audiencia_agregada_pg import PostgresAggregateStore


class PostgresAggregateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn=os.environ.get('AUDIENCE_FIXTURE_DSN','')
        if not dsn:raise unittest.SkipTest('disposable PostgreSQL required')
        params=conninfo_to_dict(dsn)
        if params.get('host')!='127.0.0.1' or params.get('port')!='55439' or params.get('dbname')!='audience_fixture' or params.get('user')!='ensayo':
            raise RuntimeError('Refusing non-fixture database')
        cls.dsn=dsn;cls.store=PostgresAggregateStore(make_conninfo(dsn,user='trofeu_preprod'))
        with psycopg.connect(dsn,autocommit=True) as db:
            db.execute('CREATE ROLE anon NOLOGIN');db.execute('CREATE ROLE authenticated NOLOGIN');db.execute('CREATE ROLE trofeu_preprod LOGIN')
            db.execute('CREATE SCHEMA trofeu_audience')
            db.execute('GRANT USAGE ON SCHEMA trofeu_audience TO trofeu_preprod, anon, authenticated')
            draft=Path(__file__).resolve().parents[1]/'docs/certificacion/AUDIENCIA-AGREGADA-DDL-BORRADOR.sql'
            db.execute(draft.read_text())

    def setUp(self):
        with psycopg.connect(self.dsn) as db:
            db.execute('TRUNCATE trofeu_audience.marginals_v2, trofeu_audience.receipts_v2')
        self.now=time();self.start=datetime.fromtimestamp(self.now,timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0);self.end=self.start+timedelta(days=1)

    def batch(self,count=10,channel='public'):
        buffer=AggregateBuffer()
        for _ in range(count):self.assertTrue(buffer.track(channel,{'page':'home','device':'mobile'},self.now))
        return replace(buffer.snapshot(),created_at=self.now)

    def report(self,channel='public',now=None):return self.store.report(self.start,self.end,channel,self.now if now is None else now)

    def test_exact_once_restart_channels_and_retention(self):
        batch=self.batch(80);self.assertEqual(self.store.apply(batch,self.now),'applied');self.assertEqual(self.store.apply(batch,self.now+1),'already')
        self.assertEqual(self.store.apply(self.batch(20,'technical'),self.now),'applied')
        self.assertEqual(self.report()['visits'],80);self.assertEqual(self.report('technical')['visits'],20);self.assertEqual(self.report()['pages'],{'home':80});self.assertIsNone(self.report()['unique'])
        self.store.cleanup(self.now+RECEIPT_SECONDS+1);self.assertEqual(self.store.apply(batch,self.now+RECEIPT_SECONDS+1),'expired');self.assertEqual(self.report(now=self.now+RECEIPT_SECONDS+1)['visits'],80)
        later=self.now+31*86400;self.store.cleanup(later);self.assertEqual(self.report(now=later)['visits'],0)

    def test_failed_rows_rollback_receipt(self):
        batch=self.batch(10);bad=replace(batch,rows=batch.rows+(('public','page',self.start.date().isoformat(),'bad',1),))
        with self.assertRaises(OSError):self.store.apply(bad,self.now)
        self.assertEqual(self.report()['visits'],0)
        with psycopg.connect(self.dsn) as db:self.assertEqual(db.execute('SELECT count(*) FROM trofeu_audience.receipts_v2').fetchone()[0],0)
        self.assertEqual(self.store.apply(batch,self.now),'applied');self.assertEqual(self.report()['visits'],10)

    def test_public_roles_cannot_read_or_write(self):
        self.store.apply(self.batch(2),self.now)
        for role in ('anon','authenticated'):
            with psycopg.connect(self.dsn) as db:
                self.assertEqual(db.execute("SELECT has_table_privilege(%s,'trofeu_audience.marginals_v2','SELECT'),has_table_privilege(%s,'trofeu_audience.marginals_v2','INSERT'),has_table_privilege(%s,'trofeu_audience.receipts_v2','SELECT')",(role,role,role)).fetchone(),(False,False,False))
                db.execute('SET LOCAL ROLE '+role)
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):db.execute('SELECT * FROM trofeu_audience.marginals_v2')
                db.rollback()
        self.assertEqual(self.report()['visits'],2)

if __name__=='__main__':unittest.main()
