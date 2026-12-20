"""Reference SQLite persistence for the isolated aggregate audience candidate.

No existing database or application path is used by this module unless explicitly
constructed by the caller. PostgreSQL must implement the same transactional
contract before enabling the candidate on the managed deployment.
"""
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import sqlite3
from audiencia_agregada import RETENTION_DAYS, RETRY_SECONDS, RECEIPT_SECONDS, public_report

SCHEMA = """
CREATE TABLE IF NOT EXISTS audience_marginals (
  channel TEXT NOT NULL CHECK(channel IN ('public','demo','technical')),
  kind TEXT NOT NULL CHECK(kind IN ('hour','page','device')),
  period TEXT NOT NULL,
  label TEXT NOT NULL,
  visits INTEGER NOT NULL CHECK(visits>0),
  CHECK((kind='hour' AND length(period)=17 AND label='total')
     OR (kind='page' AND length(period)=10 AND label IN
       ('home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more'))
     OR (kind='device' AND length(period)=10 AND label IN ('mobile','tablet','desktop'))),
  PRIMARY KEY(channel,kind,period,label)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS audience_marginals_period ON audience_marginals(period);
CREATE TABLE IF NOT EXISTS audience_receipts (
  id TEXT PRIMARY KEY NOT NULL,
  created INTEGER NOT NULL
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS audience_receipts_created ON audience_receipts(created);
"""


def cutoff_day(now):
    return (datetime.fromtimestamp(now,timezone.utc).date()-timedelta(days=RETENTION_DAYS-1)).isoformat()


def bounds(start,end):
    if any(v.tzinfo is None or v.utcoffset()!=timedelta() or v.hour or v.minute or v.second or v.microsecond
           for v in (start,end)) or not timedelta(0)<end-start<=timedelta(days=RETENTION_DAYS+1):
        raise ValueError('UTC day boundaries required')
    return start.date().isoformat(),end.date().isoformat()


class SQLiteAggregateStore:
    def __init__(self,path):
        self.path=path
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path,timeout=.2)) as db,db:
            yield db

    @staticmethod
    def _prune(db,now):
        db.execute('DELETE FROM audience_marginals WHERE period<?',(cutoff_day(now),))
        db.execute('DELETE FROM audience_receipts WHERE created<?',(int(now)-RECEIPT_SECONDS,))

    def cleanup(self,now):
        with self.connect() as db:
            self._prune(db,now)

    def apply(self,batch,now):
        """Return applied/already/expired. Storage error propagates, no ack.

        Receipt and all totals are in one transaction. Batch age check occurs
        before admitting a delayed retry, even after its old receipt was purged.
        """
        if not 0<=now-batch.created_at<=RETRY_SECONDS:
            return 'expired'
        with self.connect() as db:
            # Begin a write transaction before checking the receipt; concurrent
            # retries serialize on the unique key, not on a check-then-insert.
            inserted=db.execute('INSERT INTO audience_receipts VALUES(?,?) ON CONFLICT(id) DO NOTHING',
                                (batch.id,int(now))).rowcount
            if not inserted:
                return 'already'
            db.executemany('''INSERT INTO audience_marginals VALUES(?,?,?,?,?)
              ON CONFLICT(channel,kind,period,label) DO UPDATE SET visits=visits+excluded.visits''',
              (row for row in batch.rows if row[2][:10]>=cutoff_day(now)))
            return 'applied'

    def report(self,start,end,channel,now):
        since,until=bounds(start,end)
        # Do not expose beyond the retention window, even if a cleanup is late.
        with self.connect() as db:
            rows=db.execute('''SELECT channel,kind,period,label,visits FROM audience_marginals
                WHERE channel=? AND period>=? AND period<?''',
                (channel,max(since,cutoff_day(now)),until)).fetchall()
        return public_report(rows,since=since,until=until,channel=channel)
