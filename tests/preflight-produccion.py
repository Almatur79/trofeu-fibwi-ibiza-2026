"""Use exclusively the disposable PostgreSQL supplied by preflight-produccion.sh."""
import os
from pathlib import Path
import sys
import unittest

import psycopg
from psycopg.rows import dict_row

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'/'produccion'/'render'))
from preparar_datos import SOURCE,TARGET,dsn_guard,transfer
from servicio import settings

fixture={'PROD_SUPABASE_REF':TARGET,'PROD_POOLER_HOST':'aws-1-eu-west-1.pooler.supabase.com',
         'RENDER_EXTERNAL_URL':'https://produccion-ficticia.onrender.com','PROD_DB_PASSWORD':'fixture-database-pass',
         'PROD_ORG_INVITATION':'x'*32,'PROD_SUPABASE_KEY':'sb_publishable_ficticia'}


class Config(unittest.TestCase):
    def test_settings_are_closed_and_verify_tls(self):
        default=settings(fixture)
        self.assertFalse(default[-1])
        self.assertTrue(settings(dict(fixture,PROD_PUBLIC_MODE='approved'))[-1])
        dsn_guard(default[2],TARGET)
        for override in ({'PROD_SUPABASE_REF':SOURCE},{'PROD_PUBLIC_MODE':'true'},
                         {'RENDER_EXTERNAL_URL':'https://trofeu-ibiza-preproduccion.onrender.com'},
                         {'PROD_SUPABASE_KEY':'service_role_secret'}):
            with self.assertRaises(ValueError):
                settings(dict(fixture,**override))
        with self.assertRaises(ValueError):
            dsn_guard(default[2].replace('verify-full','require'),TARGET)


class Transfer(unittest.TestCase):
    def setUp(self):
        self.source=psycopg.connect(os.environ['TEST_SOURCE'],row_factory=dict_row)
        self.target=psycopg.connect(os.environ['TEST_TARGET'],row_factory=dict_row)
        self.addCleanup(self.source.close)
        self.addCleanup(self.target.close)
        self.target.execute('truncate public.players,public.coaches,public.teams,public.matches,public.team_kits,trofeu_private.team_crests')
        self.target.commit()

    def run_transfer(self,apply=False,rosters_only=True):
        result=transfer(self.source,self.target,rosters_only,apply)
        self.source.rollback()
        self.target.commit()
        return result

    def test_plan_apply_replay_and_privacy(self):
        self.assertEqual({'public.players':1,'public.coaches':1},self.run_transfer())
        self.assertEqual(0,self.target.execute('select count(*) n from public.players').fetchone()['n'])
        self.target.rollback()
        self.assertEqual({'public.players':1,'public.coaches':1},self.run_transfer(True))
        self.assertEqual({'public.players':0,'public.coaches':0},self.run_transfer(True))
        self.assertFalse(self.target.execute('select published from public.players').fetchone()['published'])
        self.assertFalse(self.target.execute('select published from public.coaches').fetchone()['published'])

    def test_initial_transfer_and_conflict_with_activity(self):
        plan=self.run_transfer(rosters_only=False)
        self.assertEqual(6,sum(plan.values()))
        self.assertEqual(plan,self.run_transfer(True,False))
        self.assertEqual(0,sum(self.run_transfer(True,False).values()))
        self.target.execute("update public.matches set status='live' where id='fixture'")
        self.target.commit()
        with self.assertRaisesRegex(ValueError,'actividad deportiva'):
            self.run_transfer(True,False)
        self.target.rollback()
        self.assertEqual('live',self.target.execute('select status from public.matches').fetchone()['status'])

    def test_refuses_different_uuid_for_same_shirt(self):
        self.target.execute("insert into public.players values ('00000000-0000-0000-0000-000000000003','a','Ficticio',9,false)")
        self.target.commit()
        with self.assertRaisesRegex(ValueError,'duplicada'):
            self.run_transfer(True)
        self.target.rollback()
        self.assertEqual(0,self.target.execute('select count(*) n from public.coaches').fetchone()['n'])

if __name__=='__main__':
    unittest.main()
