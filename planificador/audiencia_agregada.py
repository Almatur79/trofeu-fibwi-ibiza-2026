"""Candidate core: no visitor, fingerprint, IP, language or location identifiers.

This module is deliberately not yet wired to production. Counters are independent
marginals, not per-visit rows or joined device/page/instant combinations.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from time import time
from uuid import uuid4

CHANNELS = frozenset(('public', 'demo', 'technical'))
PAGES = frozenset(('home','matches','standings','teams','knockouts','groups',
                   'venues','favorites','news','ibiza','more'))
DEVICES = frozenset(('mobile','tablet','desktop'))
MAX_PENDING = 1024  # page views, not number of aggregate keys
RETENTION_DAYS = 30
RETRY_SECONDS = 900
RECEIPT_SECONDS = 2 * 86400


def keys_for_view(channel, body, now):
    """Strict schema. Unexpected legacy or identity fields are rejected, not stored."""
    if channel not in CHANNELS or not isinstance(body, dict) or set(body) != {'page','device'}:
        return ()
    page, device = body['page'], body['device']
    if not isinstance(page,str) or not isinstance(device,str) or page not in PAGES or device not in DEVICES:
        return ()
    stamp = datetime.fromtimestamp(now, timezone.utc)
    day = stamp.strftime('%Y-%m-%d')
    hour = stamp.strftime('%Y-%m-%dT%H:00Z')
    return ((channel,'hour',hour,'total'), (channel,'page',day,page),
            (channel,'device',day,device))


@dataclass(frozen=True)
class Batch:
    # This UUID identifies a server-side write transaction, never a visitor.
    id: str
    rows: tuple
    views: int
    created_at: float = field(default_factory=time)


class AggregateBuffer:
    """Bounded, nonblocking admission. Snapshot/retry uses the same batch ID.

    Storage adapter must apply each batch atomically and idempotently; keep an
    in-flight batch unchanged until commit is confirmed. Caller serializes flushes.
    """
    def __init__(self, limit=MAX_PENDING):
        if limit < 1:
            raise ValueError('invalid pending limit')
        self.limit=limit
        self.lock=Lock()
        self.pending=Counter()
        self.views=0
        self.batch=None

    def track(self, channel, body, now, *, opted_out=False):
        if opted_out:
            return False
        keys=keys_for_view(channel,body,now)
        if not keys or not self.lock.acquire(blocking=False):
            return False
        try:
            reserved=self.batch.views if self.batch is not None else 0
            if self.views+reserved>=self.limit:
                return False
            self.pending.update(keys)
            self.views+=1
            return True
        finally:
            self.lock.release()

    def snapshot(self):
        with self.lock:
            if self.batch is None and self.views:
                self.batch=Batch(str(uuid4()),tuple((*key,n) for key,n in sorted(self.pending.items())),self.views)
                self.pending.clear()
                self.views=0
            return self.batch

    def acknowledge(self,batch_id):
        with self.lock:
            if self.batch is not None and batch_id==self.batch.id:
                self.batch=None
                return True
            return False


def public_report(rows, *, since, until, channel='public'):
    """Rows are (channel, kind, UTC period, label, count), bounds are UTC dates.

    Only complete days, only positive aggregate rows. Missing metrics are null,
    never zero people or a claimed approximation from HTTP requests.
    """
    first,last=(datetime.strptime(x,'%Y-%m-%d').date() for x in (since,until))
    if channel not in CHANNELS or not 0 < (last-first).days <= RETENTION_DAYS+1:
        raise ValueError('invalid interval/channel')
    result={'hours':Counter(),'days':Counter(),'pages':Counter(),'devices':Counter()}
    for source,kind,period,label,count in rows:
        if source!=channel or not since<=period[:10]<until or not isinstance(count,int) or count<1:
            continue
        if kind=='hour' and label=='total':
            result['hours'][period]+=count
            result['days'][period[:10]]+=count
        elif kind=='page' and label in PAGES:
            result['pages'][label]+=count
        elif kind=='device' and label in DEVICES:
            result['devices'][label]+=count
    return {'visits':sum(result['hours'].values()),'unique':None,'active':None,'peak':None,
            'geography':None,'coverage':'best_effort_page_views',
            **{name:dict(sorted(values.items())) for name,values in result.items()}}
