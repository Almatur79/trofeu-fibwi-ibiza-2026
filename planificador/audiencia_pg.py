"""Best-effort collection with bounded, transactional PostgreSQL batches."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from threading import Event, Lock, Thread
from time import time
from uuid import uuid4

import psycopg
from psycopg.types.json import Jsonb
from audiencia import CHANNELS, DAYS, event_from_request
from audiencia_geo import aggregate, UNKNOWN

FLUSH_SECONDS = 12
MAX_PENDING = 1024
MAX_PER_BATCH = 256
# 500 MB free project. Reserve almost all capacity for the competition.
MAX_SCHEMA_BYTES = 24 * 1024**2


class PersistentAudience:
    def __init__(self, dsn, geo_enabled=False):
        self.dsn = dsn
        self.geo_enabled = geo_enabled
        self.lock = Lock()
        self.pending = {}
        self.recent = {}
        self.stopped = Event()
        self.batch = None
        self.last_cleanup = -1
        self.worker = Thread(target=self._run, name='audience-writer', daemon=True)
        self.worker.start()

    def connect(self):
        return psycopg.connect(self.dsn, connect_timeout=3,
            options='-c application_name=trofeu_audience -c statement_timeout=1500 -c lock_timeout=150')

    def track(self, channel, body, now, geo=None):
        event = event_from_request(channel,body,now)
        if event is None:
            return False
        if self.geo_enabled:
            event = (*event, geo if geo is not None else UNKNOWN)
        key = event[:4]
        with self.lock:
            if key in self.pending or key in self.recent:
                return True
            if len(self.pending)>=MAX_PENDING:
                return False
            self.pending[key] = event
        return True

    def close(self):
        self.stopped.set()
        self.worker.join(timeout=3)

    def _run(self):
        while not self.stopped.wait(FLUSH_SECONDS):
            self.flush()
        for _ in range((MAX_PENDING+MAX_PER_BATCH-1)//MAX_PER_BATCH):
            if not self.flush():
                break
            with self.lock:
                if not self.pending:
                    break

    def flush(self):
        now = int(time())//60
        with self.lock:
            self.recent = {key:minute for key,minute in self.recent.items() if minute>=now-2}
            if self.batch is None and self.pending:
                self.batch = uuid4(), list(self.pending.values())[:MAX_PER_BATCH]
            batch = self.batch
        if batch is None and self.last_cleanup>=now//60:
            return True
        try:
            with self.connect() as db:
                if self.last_cleanup<now//60:
                    self._prune(db,now)
                if batch is not None:
                    self._store(db,*batch,now)
        except (psycopg.Error,OSError):
            return False
        self.last_cleanup=now//60
        if batch is not None:
            with self.lock:
                for event in batch[1]:
                    key=event[:4]
                    self.pending.pop(key,None)
                    self.recent[key]=event[2]
                self.batch=None
        return True

    def _prune(self, db, now):
        if self.geo_enabled:
            db.execute('delete from trofeu_audience.geo_daily where day<%s',((now-DAYS*1440)//1440,))
        for table,column,cutoff in (
            ('hourly','hour',(now-DAYS*1440)//60),('visitors','day',(now-DAYS*1440)//1440),
            ('presence','minute',now-4),('peaks','minute',now-DAYS*1440),('batches','minute',now-2880),
        ):
            db.execute(f'delete from trofeu_audience.{table} where {column}<%s',(cutoff,))

    def _store(self, db, batch_id, events, now):
        if not db.execute("""insert into trofeu_audience.batches values(%s,%s)
              on conflict do nothing returning id""",(batch_id,now)).fetchone():
            return
        size=db.execute("""select sum(pg_total_relation_size(oid)) from pg_class
              where relnamespace='trofeu_audience'::regnamespace and relkind='r'""").fetchone()[0]
        if size>=MAX_SCHEMA_BYTES:
            return
        counts=Counter()
        geo_counts=Counter()
        visitors=set()
        presence={}
        for event in events:
            channel,digest,minute,page,device,language=event[:6]
            if minute>=now-4:
                key=channel,digest
                presence[key]=max(minute,presence.get(key,minute))
            if page!='active':
                counts[minute//60,channel,page,device,language]+=1
                visitors.add((minute//1440,channel,digest))
                if self.geo_enabled and len(event)==7:
                    geo_counts[minute//1440,channel,page,*event[6]]+=1
        db.execute("""insert into trofeu_audience.hourly
          select * from jsonb_to_recordset(%s) as x(hour bigint,channel text,page text,device text,language text,visits int)
          on conflict(hour,channel,page,device,language) do update set visits=hourly.visits+excluded.visits""",
          (Jsonb([dict(zip(('hour','channel','page','device','language','visits'),(*key,n))) for key,n in counts.items()]),))
        if geo_counts:
            db.execute("""insert into trofeu_audience.geo_daily
              select * from jsonb_to_recordset(%s) as x(day bigint,channel text,page text,country text,region text,city text,visits int)
              on conflict(day,channel,page,country,region,city) do update set visits=geo_daily.visits+excluded.visits""",
              (Jsonb([dict(zip(('day','channel','page','country','region','city','visits'),(*key,n))) for key,n in geo_counts.items()]),))
        db.execute("""insert into trofeu_audience.visitors
          select * from jsonb_to_recordset(%s) as x(day bigint,channel text,digest text)
          on conflict do nothing""",
          (Jsonb([dict(day=day,channel=channel,digest=digest) for day,channel,digest in visitors]),))
        db.execute("""insert into trofeu_audience.presence
          select * from jsonb_to_recordset(%s) as x(channel text,digest text,minute bigint)
          on conflict(channel,digest) do update set minute=greatest(presence.minute,excluded.minute)""",
          (Jsonb([dict(channel=channel,digest=digest,minute=minute) for (channel,digest),minute in presence.items()]),))
        db.execute("""insert into trofeu_audience.peaks
          select %s,channel,total from (
           select coalesce(channel,'all') channel,count(*) total from trofeu_audience.presence
           where minute>=%s group by rollup(channel)
          ) counts on conflict(minute,channel) do update set active=greatest(peaks.active,excluded.active)""",
          (now,now-4))

    def report(self,start,end,channel,now):
        try:
            return self._report(start,end,channel,now)
        except psycopg.Error as error:
            raise OSError('Almacenamiento de audiencia no disponible') from error

    def _report(self, start, end, channel, now):
        if channel not in (*CHANNELS,'all') or end<=start or end-start>timedelta(days=DAYS+1):
            raise ValueError('Intervalo o tráfico inválido.')
        if any(value.hour or value.minute or value.second or value.microsecond or value.utcoffset()!=timedelta()
               for value in (start,end)):
            raise ValueError('Selecciona días completos UTC.')
        since,until=(int(value.timestamp()) for value in (start,end))
        now=int(now)//60
        with self.connect() as db:
            rows=db.execute("""select hour,channel,page,device,language,visits from trofeu_audience.hourly
               where hour>=%s and hour<%s and (%s='all' or channel=%s)""",
              (since//3600,until//3600,channel,channel)).fetchall()
            unique=db.execute("""select count(distinct (channel,digest)) from trofeu_audience.visitors
               where day>=%s and day<%s and (%s='all' or channel=%s)""",
              (since//86400,until//86400,channel,channel)).fetchone()[0]
            active=db.execute("""select count(*) from trofeu_audience.presence where minute>=%s
               and minute<%s and (%s='all' or channel=%s)""",
              (max(now-4,since//60),until//60,channel,channel)).fetchone()[0]
            peak=db.execute("""select coalesce(max(active),0) from trofeu_audience.peaks
               where minute>=%s and minute<%s and channel=%s""",
              (since//60,until//60,channel)).fetchone()[0]
            geo_rows=db.execute("""select country,region,city,sum(visits) from trofeu_audience.geo_daily
               where day>=%s and day<%s and (%s='all' or channel=%s) group by country,region,city""",
                (since//86400,until//86400,channel,channel)).fetchall() if self.geo_enabled else []
        counts={key:Counter() for key in ('pages','devices','languages','channels','hours','days')}
        for hour,source,page,device,language,visits in rows:
            stamp=datetime.fromtimestamp(hour*3600,timezone.utc).strftime('%Y-%m-%dT%H:00Z')
            for key, value in (('pages',page),('devices',device),('languages',language),('channels',source),
                               ('hours',stamp),('days',stamp[:10])):
                counts[key][value]+=visits
        return {'visits':sum(counts['hours'].values()),'unique':unique,'active':active,'peak':peak,
                **{key:dict(sorted(values.items())) for key,values in counts.items()},
                **(aggregate(geo_rows) if self.geo_enabled else {})}
