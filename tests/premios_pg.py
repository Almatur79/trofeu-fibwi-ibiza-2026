"""Integration checks against a disposable PostgreSQL seed with the awards migration."""
import json
import os
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import unittest
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

import premios
from servidor import App, PostgresSession


def uid(n):
    return str(UUID(int=n))


class AwardsTest(unittest.TestCase):
    def setUp(self):
        self.conn = psycopg.connect(os.environ['TROFEU_TEST_AWARDS_DSN'], row_factory=dict_row)
        self.addCleanup(self.conn.close)
        self.db = PostgresSession(self.conn)
        self.conn.execute("set role trofeu_worker")

    def scalar(self, sql):
        return next(iter(self.conn.execute(sql).fetchone().values()))

    def vote(self, mid, votes, actor=10):
        return premios.save_ballot(self.db, premios.fixture(self.db, mid), uid(actor), {'votes':votes})

    def test_two_votes_retry_and_correction(self):
        before = self.scalar("select md5(string_agg(m::text,',' order by id)) from public.matches m")
        self.assertEqual(self.vote('one', {'a':uid(2),'b':uid(1)})['votes'], {'a':uid(2),'b':uid(1)})
        stamp = self.scalar("select updated_at from trofeu_awards.votes where voter_team_id='a'")
        self.vote('one', {'a':uid(2)})
        self.assertEqual(stamp, self.scalar("select updated_at from trofeu_awards.votes where voter_team_id='a'"))
        self.assertEqual(self.vote('one', {'a':uid(3)})['votes'], {'a':uid(3),'b':uid(1)})
        self.assertEqual(2, self.scalar('select count(*) from trofeu_awards.votes'))
        self.assertEqual(before, self.scalar("select md5(string_agg(m::text,',' order by id)) from public.matches m"))

    def test_atomic_validation(self):
        for votes in ({'a':uid(2),'b':uid(4)},{'a':uid(1)},{'a':uid(5)},{'c':uid(2)}):
            with self.assertRaises(premios.AwardError):
                self.vote('one', votes)
        self.assertEqual(0, self.scalar('select count(*) from trofeu_awards.votes'))

    def test_disallowed_status_and_unassigned_actor(self):
        for match in ('scheduled','cancelled','other'):
            with self.subTest(match=match), self.assertRaises(premios.AwardError), self.conn.transaction():
                self.vote(match, {'a':uid(2)})

    def test_ties_pending_and_manual_confirmation(self):
        self.vote('one', {'a':uid(2),'b':uid(1)})
        self.vote('two', {'a':uid(3)})
        result = premios.overview(self.db)
        self.assertEqual(set(result['rankings']), set(premios.CATEGORIES))
        self.assertEqual([1,1,1], [p['position'] for p in result['rankings']['u9']])
        self.assertEqual({2,1,0}, {m['votes'] for m in result['matches']})
        self.assertEqual({}, result['confirmed'])
        self.assertEqual(uid(2), premios.confirm_winner(self.db,uid(11),{'category':'u9','player':uid(2)})['player_id'])
        self.vote('two', {'a':uid(3),'b':uid(1)})
        self.assertEqual({'stale':True}, premios.overview(self.db)['confirmed']['u9'])
        with self.assertRaises(premios.AwardError):
            premios.confirm_winner(self.db,uid(11),{'category':'u9','player':uid(3)})

    def test_browser_roles_have_no_database_access(self):
        for role in ('anon','authenticated','service_role'):
            self.assertFalse(self.scalar(f"select has_schema_privilege('{role}','trofeu_awards','usage')"))

    def test_sql_rejects_direct_invalid_vote(self):
        with self.assertRaises(psycopg.errors.CheckViolation), self.conn.transaction():
            self.conn.execute("insert into trofeu_awards.votes(match_id,voter_team_id,player_id,actor) values ('one','a',%s,%s)",(uid(1),uid(10)))

class AwardsHttpTest(unittest.TestCase):
    def test_authenticated_workflow_and_denials(self):
        dsn = os.environ['TROFEU_TEST_AWARDS_DSN'].replace('://postgres@', '://trofeu_worker@')
        app = App(('127.0.0.1',0), dsn, None, integrated=True)
        for token,(number,role) in {'operator':(10,'field_operator'),'admin':(11,'admin'),
            'communication':(12,'communication'),'competition':(13,'competition'),
            'superadmin':(14,'superadmin'),'advertising':(15,'advertising')}.items():
            app.sessions[token] = {'id':uid(number),'role':role,'expires':time.monotonic()+60}
        thread = threading.Thread(target=app.serve_forever)
        thread.start()
        self.addCleanup(app.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(app.shutdown)
        def request(path, token=None, body=None):
            headers = {'Authorization':f'Bearer {token}'} if token else {}
            if body is not None:
                headers['Content-Type'] = 'application/json'
            incoming = Request(f'http://127.0.0.1:{app.server_port}/api/organizacion/{path}',
                               json.dumps(body).encode() if body is not None else None, headers)
            try:
                with urlopen(incoming, timeout=5) as response:
                    return response.status,json.load(response)
            except HTTPError as error:
                return error.code, None

        self.assertEqual(401,request('premios')[0])
        self.assertEqual(403,request('premios','operator')[0])
        for role in ('communication','advertising'):
            self.assertEqual(403,request('premios',role)[0])
            self.assertEqual(403,request('voto-rival?match=one',role)[0])
            self.assertEqual(403,request('voto-rival',role,{'match':'one','votes':{'a':uid(2)}})[0])
        self.assertEqual(200,request('premios','superadmin')[0])
        self.assertEqual(200,request('voto-rival?match=other','superadmin')[0])
        self.assertEqual(403,request('voto-rival?match=other','operator')[0])
        self.assertEqual(200,request('voto-rival?match=one','operator')[0])
        self.assertEqual(403,request('voto-rival','operator',{'match':'other','votes':{'a':uid(2)}})[0])
        self.assertEqual(200,request('voto-rival','operator',{'match':'one','votes':{'a':uid(2),'b':uid(1)}})[0])
        self.assertEqual(200,request('premios','competition')[0])
        self.assertEqual(403,request('premios','competition',{'category':'u9','player':uid(2)})[0])
        self.assertEqual(200,request('premios','admin',{'category':'u9','player':uid(2)})[0])
        self.assertEqual(uid(2),request('premios','admin')[1]['confirmed']['u9']['player_id'])
        self.assertEqual(200,request('premios','superadmin',{'category':'u9','player':uid(1)})[0])
        self.assertEqual(uid(1),request('premios','superadmin')[1]['confirmed']['u9']['player_id'])
        with psycopg.connect(os.environ['TROFEU_TEST_AWARDS_DSN']) as cleanup:
            cleanup.execute('delete from trofeu_awards.winners')
            cleanup.execute('delete from trofeu_awards.votes')


if __name__ == '__main__':
    unittest.main()
