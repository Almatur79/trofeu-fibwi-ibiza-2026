"""Disposable PostgreSQL integration, never executable against a hosted database."""
import os
from datetime import datetime, timedelta, timezone
from time import time
import unittest
from urllib.parse import urlparse
from uuid import uuid4

import psycopg
from audiencia_pg import PersistentAudience


class AudiencePostgresTest(unittest.TestCase):
    def test_batch_replay_and_new_process(self):
        dsn=os.environ['TROFEU_TEST_AUDIENCE_DSN']
        target=urlparse(dsn)
        self.assertEqual((target.hostname,target.path),('127.0.0.1','/audience_test'))
        with psycopg.connect(dsn) as db:
            db.execute("set role trofeu_worker")
            now=int(time())//60
            records=[('technical','a'*64,now,'home','mobile','es'),
                     ('technical','b'*64,now,'matches','tablet','ca'),
                     ('technical','a'*64,now,'active','mobile','es')]
            batch=uuid4()
            writer=PersistentAudience(dsn)
            writer.close()
            writer._store(db,batch,records,now)
            writer._store(db,batch,records,now)
        reader=PersistentAudience(dsn)
        reader.close()
        today=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
        data=reader.report(today,today+timedelta(days=1),'technical',time())
        self.assertEqual((data['visits'],data['unique'],data['active'],data['peak']),(2,2,2,2))
        self.assertEqual(data['pages'],{'home':1,'matches':1})
        self.assertEqual(reader.report(today,today+timedelta(days=1),'demo',time())['visits'],0)
        reader.track('demo',{'visitor':'d'*32,'page':'home','device':'mobile','language':'es'},time())
        reader.dsn='postgresql://postgres@127.0.0.1:1/audience_test'
        self.assertFalse(reader.flush())
        self.assertEqual(len(reader.pending),1)
        retry_id=reader.batch[0]
        self.assertFalse(reader.flush())
        self.assertEqual(reader.batch[0],retry_id)
        reader.dsn=dsn
        self.assertTrue(reader.flush())
        self.assertFalse(reader.pending)
        self.assertEqual(reader.report(today,today+timedelta(days=1),'demo',time())['visits'],1)
        with psycopg.connect(dsn) as db:
            for role in ('anon','authenticated','service_role'):
                self.assertFalse(db.execute("select has_schema_privilege(%s,'trofeu_audience','usage')",(role,)).fetchone()[0])


if __name__=='__main__':
    unittest.main()
