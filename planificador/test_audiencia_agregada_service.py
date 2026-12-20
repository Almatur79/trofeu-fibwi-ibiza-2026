from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time
import unittest
from audiencia_agregada_service import AggregateService
from audiencia_agregada_store import SQLiteAggregateStore


class WorkerTests(unittest.TestCase):
    def test_commit_reply_lost_then_retry(self):
        with TemporaryDirectory() as temp:
            store=SQLiteAggregateStore(Path(temp)/'test.sqlite')
            class LostReply:
                def __init__(self):self.first=True
                def cleanup(self,now):store.cleanup(now)
                def report(self,*args):return store.report(*args)
                def apply(self,batch,now):
                    status=store.apply(batch,now)
                    if self.first:self.first=False;raise OSError('simulated connection loss after commit')
                    return status
            worker=AggregateService(LostReply(),start_worker=False)
            now=time();start=datetime.fromtimestamp(now,timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0);end=start+timedelta(days=1)
            for i in range(50):self.assertTrue(worker.track('public',{'page':'home','device':'mobile'},now))
            self.assertFalse(worker.flush())
            first=worker.buffer.snapshot()
            self.assertIsNotNone(first)
            self.assertTrue(worker.flush());self.assertIsNone(worker.buffer.snapshot())
            self.assertTrue(worker.flush());self.assertEqual(store.report(start,end,'public',now)['visits'],50)
            worker.close()

if __name__=='__main__':unittest.main()
