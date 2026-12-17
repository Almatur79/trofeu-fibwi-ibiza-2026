"""Integration against disposable local PostgreSQL only (requires both migrations)."""
import os
from time import time
import unittest
from urllib.parse import urlparse
from uuid import uuid4

import psycopg
from audiencia_pg import PersistentAudience

class GeoPostgresTest(unittest.TestCase):
    def test_geo_batch_replay_and_privacy_boundary(self):
        dsn=os.environ['TROFEU_TEST_AUDIENCE_DSN']
        target=urlparse(dsn)
        self.assertEqual((target.hostname,target.path),('127.0.0.1','/audience_test'))
        writer=PersistentAudience(dsn,geo_enabled=True)
        writer.close()
        now=int(time())//60
        events=[('technical',f'{i:064x}',now,'home','mobile','es',('ES','Test region','Test city')) for i in range(1,7)]
        batch=uuid4()
        with psycopg.connect(dsn) as db:
            db.execute("set role trofeu_worker")
            before=db.execute("select coalesce(sum(visits),0) from trofeu_audience.geo_daily where country='ES' and region='Test region'").fetchone()[0]
            writer._store(db,batch,events,now)
            writer._store(db,batch,events,now)
            after=db.execute("select sum(visits) from trofeu_audience.geo_daily where country='ES' and region='Test region'").fetchone()[0]
            self.assertEqual(after-before,6)
            self.assertEqual([x[0] for x in db.execute("select column_name from information_schema.columns where table_schema='trofeu_audience' and table_name='geo_daily' order by ordinal_position")],
                            ['day','channel','page','country','region','city','visits'])
            for role in ('anon','authenticated','service_role'):
                self.assertFalse(db.execute("select has_table_privilege(%s,'trofeu_audience.geo_daily','SELECT')",(role,)).fetchone()[0])
            db.rollback()
