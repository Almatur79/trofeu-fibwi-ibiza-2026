import concurrent.futures
import json
import unittest
from audiencia_agregada import AggregateBuffer, keys_for_view, public_report

NOW=1797768000

class AggregateTests(unittest.TestCase):
    def test_strict_payload(self):
        for extra in ('visitor','ip','email','location','language','fingerprint','timestamp'):
            self.assertFalse(keys_for_view('public',{'page':'home','device':'mobile',extra:'secret'},NOW))
        for body in ({'page':'active','device':'mobile'},{'page':[], 'device':'mobile'}, {'page':'home','device':'gps'},None,{}):
            self.assertFalse(keys_for_view('public',body,NOW))
        self.assertFalse(keys_for_view('forged',{'page':'home','device':'mobile'},NOW))

    def test_opt_out_and_separate_dimensions(self):
        buffer=AggregateBuffer()
        view={'page':'home','device':'mobile'}
        self.assertFalse(buffer.track('public',view,NOW,opted_out=True))
        self.assertIsNone(buffer.snapshot())
        for i in range(1000): self.assertTrue(buffer.track('public',view,NOW+i%50))
        batch=buffer.snapshot()
        self.assertEqual(batch.views,1000)
        self.assertEqual(len(batch.rows),3)
        self.assertEqual({row[-1] for row in batch.rows},{1000})
        self.assertNotIn('mobile',json.dumps([r for r in batch.rows if r[1]=='page']))
        self.assertNotIn('home',json.dumps([r for r in batch.rows if r[1]=='device']))

    def test_retry_and_bound(self):
        buffer=AggregateBuffer(limit=4); view={'page':'home','device':'mobile'}
        for i in range(3): self.assertTrue(buffer.track('public',view,NOW))
        first=buffer.snapshot()
        self.assertTrue(buffer.track('public',view,NOW))
        self.assertFalse(buffer.track('public',view,NOW))
        self.assertEqual(first,buffer.snapshot())
        self.assertFalse(buffer.acknowledge('wrong'))
        self.assertEqual(first,buffer.snapshot())
        self.assertTrue(buffer.acknowledge(first.id))
        second=buffer.snapshot()
        self.assertEqual(second.views,1)
        self.assertNotEqual(first.id,second.id)

    def test_concurrent_saturation(self):
        buffer=AggregateBuffer(limit=1024)
        def view(i): return buffer.track('public',{'page':'home','device':'mobile'},NOW+i%10)
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
            accepted=sum(pool.map(view, range(5000)))
        batch=buffer.snapshot()
        self.assertEqual(batch.views,accepted)
        self.assertTrue(0<accepted<=1024)
        self.assertEqual(sum(r[-1] for r in batch.rows),3*accepted)

    def test_report_only_public_and_utc_days(self):
        buffer=AggregateBuffer()
        for channel in ('public','demo','technical'):
            for i in range(5): buffer.track(channel,{'page':'matches','device':'tablet'},NOW)
        rows=buffer.snapshot().rows
        day=next(r[2] for r in rows if r[0]=='public' and r[1]=='page')
        from datetime import date,timedelta
        end=str(date.fromisoformat(day)+timedelta(days=1))
        report=public_report(rows,since=day,until=end)
        self.assertEqual(report['visits'],5)
        self.assertEqual(report['pages'],{'matches':5})
        self.assertEqual(report['devices'],{'tablet':5})
        self.assertEqual(report['days'],{day:5})
        for name in ('unique','active','peak','geography'): self.assertIsNone(report[name])
        self.assertEqual(public_report(rows,since=end,until=str(date.fromisoformat(end)+timedelta(days=1)))['visits'],0)
        with self.assertRaises(ValueError): public_report(rows,since=day,until=day)

if __name__=='__main__': unittest.main()
