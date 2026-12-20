"""Best-effort worker for aggregate-only audience storage adapters."""
from threading import Event, Lock, Thread
from time import time
import sqlite3
from audiencia_agregada import AggregateBuffer
from audiencia_agregada_store import SQLiteAggregateStore

FLUSH_SECONDS=12


class AggregateService:
    def __init__(self,store,*,clock=time,interval=FLUSH_SECONDS,start_worker=True):
        self.store=store;self.clock=clock;self.interval=interval
        self.buffer=AggregateBuffer();self.flush_lock=Lock();self.last_cleanup=-1
        self.stopped=Event();self.worker=None
        if start_worker:
            self.worker=Thread(target=self._run,name='audience-aggregate',daemon=True)
            self.worker.start()

    def track(self,channel,body,now):
        return self.buffer.track(channel,body,now)

    def report(self,start,end,channel,now):
        return self.store.report(start,end,channel,now)

    def flush(self):
        if not self.flush_lock.acquire(blocking=False):return False
        try:
            batch=self.buffer.snapshot();now=self.clock()
            try:
                hour=int(now)//3600
                if self.last_cleanup!=hour:
                    self.store.cleanup(now);self.last_cleanup=hour
                if batch is None:return True
                status=self.store.apply(batch,now)
            except (OSError,sqlite3.Error):
                # Preserve the same batch ID on a failure; stored aggregates
                # remain correct even if success was lost after commit.
                return False
            if status not in ('applied','already','expired'):return False
            return self.buffer.acknowledge(batch.id)
        finally:self.flush_lock.release()

    def _run(self):
        while not self.stopped.wait(self.interval):self.flush()
        for _ in range(2):
            if not self.flush():break

    def close(self):
        self.stopped.set()
        if self.worker is not None:self.worker.join(timeout=3)


class AggregateSQLiteAudience(AggregateService):
    def __init__(self,path,**options):super().__init__(SQLiteAggregateStore(path),**options)


class DisabledAggregateAudience:
    def track(self,channel,body,now):return False
    def report(self,start,end,channel,now):raise OSError('Aggregate audience is disabled')
    def close(self):pass
