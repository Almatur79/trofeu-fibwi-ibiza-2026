"""Opt-in, bounded audience records kept apart from competition storage."""
from collections import Counter, defaultdict
from contextlib import contextmanager, closing
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import re
import sqlite3

CHANNELS = ('demo', 'technical', 'public')
PAGES = ('home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more')
LANGUAGES = ('es','ca','en','pt','uz')
DEVICES = ('mobile','tablet','desktop')
DAYS = 30
MAX_ROWS = 100_000


def event_from_request(channel, body, now):
    if not isinstance(body,dict):
        return None
    visitor, page, device, language = (body.get(k) for k in ('visitor','page','device','language'))
    if channel not in CHANNELS or not isinstance(visitor,str) or not re.fullmatch('[a-f0-9]{32}',visitor):
        return None
    if page not in (*PAGES,'active') or device not in DEVICES or language not in LANGUAGES:
        return None
    return channel, hashlib.sha256(visitor.encode()).hexdigest(), int(now)//60, page, device, language


class Audience:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path,timeout=.2)) as db, db:
            db.execute("""create table if not exists audience(
                channel text, visitor text, minute integer, page text, device text, language text,
                primary key(channel, visitor, minute, page)) without rowid""")
            db.execute('create index if not exists audience_minute on audience(minute)')
            db.execute("""create table if not exists audience_active(
                channel text, visitor text, minute integer, primary key(channel,visitor)) without rowid""")
            db.execute("""create table if not exists audience_peak(
                channel text, minute integer, value integer, primary key(channel,minute)) without rowid""")
            yield db

    def track(self, channel, body, now):
        event=event_from_request(channel,body,now)
        if event is None:
            return False
        channel,visitor,minute,page,device,language=event
        with self.connect() as db:
            db.execute('delete from audience_active where minute<?',(minute-4,))
            db.execute("""insert into audience_active values(?,?,?)
                on conflict(channel,visitor) do update set minute=excluded.minute""",(channel,visitor,minute))
            for source,count in db.execute("""select channel,count(*) from audience_active group by channel
                     union all select 'all',count(*) from audience_active""").fetchall():
                db.execute("""insert into audience_peak values(?,?,?)
                   on conflict(channel,minute) do update set value=max(value,excluded.value)""",(source,minute,count))
            if page!='active':
                db.execute('delete from audience where minute<?',(minute-DAYS*1440,))
                db.execute('delete from audience_peak where minute<?',(minute-DAYS*1440,))
                if db.execute('select count(*) from audience').fetchone()[0] >= MAX_ROWS:
                    return False
                db.execute('insert or ignore into audience values (?,?,?,?,?,?)',
                           (channel,visitor,minute,page,device,language))
        return True

    def report(self, start, end, channel, now):
        if channel not in (*CHANNELS,'all') or end<=start or end-start>timedelta(days=DAYS+1):
            raise ValueError('Intervalo o tráfico inválido.')
        since, until = (int(value.timestamp())//60 for value in (start,end))
        query = 'select channel,visitor,minute,page,device,language from audience where minute>=? and minute<?'
        args = (since,until)
        if channel!='all':
            query += ' and channel=?'
            args += (channel,)
        minutes = int(now)//60
        with self.connect() as db:
            db.execute('delete from audience where minute<?',(minutes-DAYS*1440,))
            db.execute('delete from audience_peak where minute<?',(minutes-DAYS*1440,))
            db.execute('delete from audience_active where minute<?',(minutes-4,))
            rows = db.execute(query,args).fetchall()
            active = db.execute("""select count(*) from audience_active
                where minute>=? and minute<? and (?='all' or channel=?)""",(since,until,channel,channel)).fetchone()[0]
            peak = db.execute("""select coalesce(max(value),0) from audience_peak
                where minute>=? and minute<? and channel=?""",(since,until,channel)).fetchone()[0]
        counts = defaultdict(Counter)
        unique = set()
        visits = 0
        for source,visitor,minute,page,device,language in rows:
            if page=='active':
                continue
            unique.add((source,visitor))
            visits += 1
            for key, value in (('pages',page),('devices',device),('languages',language),('channels',source)):
                counts[key][value] += 1
            hour = datetime.fromtimestamp(minute*60,timezone.utc).isoformat(timespec='minutes')[:13]+':00Z'
            counts['hours'][hour] += 1
            counts['days'][hour[:10]] += 1
        return {'visits':visits,'unique':len(unique),'active':active,'peak':peak,'limit':len(rows)>=MAX_ROWS,
                **{key:dict(sorted(counts[key].items())) for key in ('pages','devices','languages','channels','hours','days')}}
