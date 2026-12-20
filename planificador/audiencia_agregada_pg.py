"""Candidate Supabase/PostgreSQL adapter. Requires reviewed isolated DDL.
No database access on module import; errors never enter the sports write path.
"""
import psycopg
from psycopg.types.json import Jsonb
from audiencia_agregada import RETRY_SECONDS, RECEIPT_SECONDS, public_report
from audiencia_agregada_store import bounds,cutoff_day
from audiencia_agregada_service import AggregateService


class PostgresAggregateStore:
    def __init__(self,dsn):self.dsn=dsn

    def connect(self):
        return psycopg.connect(self.dsn,connect_timeout=3,
            options='-c application_name=trofeu_audience_aggregate -c statement_timeout=1500 -c lock_timeout=150')

    def cleanup(self,now):
        try:
            with self.connect() as db:
                db.execute('DELETE FROM trofeu_audience.marginals_v2 WHERE period<%s',(cutoff_day(now),))
                db.execute('DELETE FROM trofeu_audience.receipts_v2 WHERE created<%s',(int(now)-RECEIPT_SECONDS,))
        except psycopg.Error as error:raise OSError('Aggregate audience storage unavailable') from error

    def apply(self,batch,now):
        if not 0<=now-batch.created_at<=RETRY_SECONDS:return 'expired'
        try:
            with self.connect() as db:
                if not db.execute('''INSERT INTO trofeu_audience.receipts_v2(id,created)
                    VALUES(%s,%s) ON CONFLICT(id) DO NOTHING RETURNING id''',(batch.id,int(now))).fetchone():
                    return 'already'
                rows=[dict(zip(('channel','kind','period','label','visits'),row)) for row in batch.rows
                    if row[2][:10]>=cutoff_day(now)]
                if rows:
                    db.execute('''INSERT INTO trofeu_audience.marginals_v2(channel,kind,period,label,visits)
                       SELECT channel,kind,period,label,visits FROM jsonb_to_recordset(%s)
                         AS x(channel text,kind text,period text,label text,visits bigint)
                       ON CONFLICT(channel,period,kind,label) DO UPDATE SET visits=marginals_v2.visits+excluded.visits''',
                       (Jsonb(rows),))
                return 'applied'
        except psycopg.Error as error:raise OSError('Aggregate audience storage unavailable') from error

    def report(self,start,end,channel,now):
        since,until=bounds(start,end)
        try:
            with self.connect() as db:
                rows=db.execute('''SELECT channel,kind,period,label,visits FROM trofeu_audience.marginals_v2
                  WHERE channel=%s AND period>=%s AND period<%s''',
                  (channel,max(since,cutoff_day(now)),until)).fetchall()
        except psycopg.Error as error:raise OSError('Aggregate audience storage unavailable') from error
        return public_report(rows,since=since,until=until,channel=channel)


class PersistentAggregateAudience(AggregateService):
    def __init__(self,dsn,**options):super().__init__(PostgresAggregateStore(dsn),**options)
