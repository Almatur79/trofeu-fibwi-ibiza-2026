"""Run independent oracle checks and differential randomized scenarios."""
from collections import Counter
import random
from pathlib import Path
import sys
import unittest

import oraculo as ref
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from acta import totals
from competicion import matches_with_results, score_update, standings

SEED=20261229
FIELDS=('home_score','away_score','home_fair_play','away_fair_play')


def score(payload):
    return {'status':'finished',**dict(zip(FIELDS,payload))}


class IndependentChecks(unittest.TestCase):
    def test_knockout_validates_sources_and_preserves_fixed_participants(self):
        rows,_=matches_with_results(None,{},{})
        final=next(mid for mid,row in rows.items() if row['phase']=='final')
        fixed=next(row for row in rows.values() if row['phase']=='group' and row['category_id']==rows[final]['category_id'])
        variants={mid:dict(row) for mid,row in rows.items()}
        variants[final].update(home_source=None,home_team_id=fixed['home_team_id'])
        self.assertEqual(matches_with_results(None,{},{},variants)[0][final]['home_team_id'],fixed['home_team_id'])
        for source in ('0A','W:inexistente','L:'+final):
            variants[final]['home_source']=source
            with self.subTest(source=source),self.assertRaisesRegex(ValueError,'Origen|circular'):
                matches_with_results(None,{},{},variants)

    def test_schedule_and_mutation_sensitivity(self):
        book=ref.CANDIDATE['partidos']
        self.assertEqual(len(ref.FIXTURES),146)
        self.assertEqual(len(ref.TEAMS),51)
        self.assertEqual(len(ref.DATA['categories']),6)
        self.assertEqual(len({r[2] for r in book.values()}),6)
        self.assertFalse(ref.schedule_errors(book))
        self.assertEqual(len(list(ref.paths())),373)
        self.assertGreaterEqual(min(len(route) for _,_,route in ref.paths()),5)
        eligible={i for t,_,route in ref.paths() if t=='u11-03' for i in route}
        a=next(iter(sorted(eligible)))
        changed={**book,a:[3810,4,*book[a][2:]]}
        self.assertIn('CE Cide',ref.schedule_errors(changed))
        cad=next(i for i,m in ref.FIXTURES.items() if 'cad-02' in (m['away_team_id'],m['home_team_id']))
        sub=next(i for i,m in ref.FIXTURES.items() if 'u11-02' in (m['away_team_id'],m['home_team_id']))
        self.assertIn('CD Génova',ref.schedule_errors({**book,sub:[*book[cad][:2],*book[sub][2:]]}))
        self.assertIn('formato',ref.schedule_errors({**book,cad:[*book[cad][:3],2]}))

    def test_local_time_and_windows(self):
        rows,_=matches_with_results(ref.CANDIDATE['partidos'],{}, {})
        from datetime import datetime
        for key,row in rows.items():
            stamp=ref.timestamp(ref.CANDIDATE['partidos'][key][0])
            self.assertEqual(stamp,datetime.fromisoformat(row['kickoff_at']))
        self.assertEqual(Counter(ref.timestamp(r[0]).day for r in ref.CANDIDATE['partidos'].values()),{27:26,28:64,29:56})

    def assert_table(self,group,payload):
        tiers,expected=ref.rankings(group,payload)
        actual=standings(*group,{k:score(v) for k,v in payload.items()},{})['rows']
        for pos,tier in enumerate(tiers):
            first=sum(map(len,tiers[:pos]))
            part=actual[first:first+len(tier)]
            self.assertEqual({r['team'] for r in part},tier)
            for row in part:
                self.assertEqual(tuple(row[k] for k in ('points','gd','against','fp','played')),expected[row['team']])
                self.assertEqual(row['unresolved'],len(tier)>1)

    def test_random_and_corner_case_group_tables(self):
        gen=random.Random(SEED)
        groups=list(ref.GROUPS)
        for n in range(10000):
            group=groups[n%len(groups)]
            payload={}
            for key,match in ref.FIXTURES.items():
                if match['phase']!='group' or (match['category_id'],match['group_name'])!=group:
                    continue
                if n%31==1 and gen.randrange(3)==0:
                    continue
                if n%31==0:
                    payload[key]=(0,0,0,0)
                elif n%17==0:
                    payload[key]=(26,0,gen.randrange(7),gen.randrange(7))
                else:
                    payload[key]=(gen.randrange(5),gen.randrange(5),gen.randrange(8),gen.randrange(8))
            self.assert_table(group,payload)

    def test_full_tournaments_with_multiple_classifications_and_winners(self):
        gen=random.Random(SEED+1)
        for repeat in range(80):
            groups={}
            known={}
            for key,m in ref.FIXTURES.items():
                if m['phase']=='group':
                    known[key]=tuple(gen.randrange(k) for k in (7,7,9,9))
            results={k:score(v) for k,v in known.items()}
            for (category,g) in ref.GROUPS:
                ordered=[]
                for tier in ref.rankings((category,g),known)[0]:
                    shuffled=sorted(tier)
                    gen.shuffle(shuffled)
                    ordered.extend(shuffled)
                groups[category+'-'+g]=ordered
            winners={}
            for phase in ('semifinal','consolation','final','third_place'):
                rows,_=matches_with_results(None,results,groups)
                for key,m in ref.FIXTURES.items():
                    if m['phase']!=phase:
                        continue
                    def team(source):
                        if ':' in source:
                            typ,prev=source.split(':',1)
                            return winners[prev][0 if typ=='W' else 1]
                        return groups[m['category_id']+'-'+source[-1]][int(source[:-1])-1]
                    a,b=[team(m[side+'_source']) for side in ('home','away')]
                    self.assertNotEqual(a,b)
                    self.assertEqual((rows[key]['home_team_id'],rows[key]['away_team_id']),(a,b))
                    # Both sides win across the 80 repetitions, including via penalties.
                    home=bool(gen.getrandbits(1))
                    if gen.getrandbits(1):
                        raw=(3,1) if home else (1,3)
                        extra={}
                    else:
                        raw=(2,2)
                        extra=dict(zip(('home_penalties','away_penalties'),(5,4) if home else (4,5)))
                    results[key]=score_update(rows[key],{**score((*raw,0,0)),**extra})
                    winners[key]=(a,b) if home else (b,a)
            self.assertEqual(len(results),146)

    def test_rejects_conflicting_status_and_score_without_mutating_current(self):
        row={'status':'scheduled','scoring_mode':'manual','phase':'semifinal',
             'home_team_id':'X','away_team_id':'Y'}
        cases=[
            ({'status':'cancelled'},{'status':'live'},'Transición'),
            ({},{'scoring_mode':'imported'},'Modo'),
            ({},{'scoring_mode':'events'},'se fija'),
            ({'status':'live','scoring_mode':'events','home_score':0,'away_score':0},{'home_score':1},'automáticamente'),
            ({},{'home_score':100,'away_score':0},'inválidos'),
            ({},{'status':'finished','home_score':1},'ambos'),
            ({'away_team_id':None},{'status':'finished','home_score':1,'away_score':0},'pendientes'),
        ]
        for baseline,request,message in cases:
            current={**row,**baseline}
            saved=dict(current)
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError,message):
                    score_update(current,request)
                self.assertEqual(current,saved)

    def test_cautions_require_the_correct_sequence_after_cancellation(self):
        game={'home_team_id':'X','away_team_id':'Y'}
        yellow={'team_id':'X','player_id':'X-3','event_type':'yellow_card'}
        second={**yellow,'event_type':'second_yellow'}
        with self.assertRaisesRegex(ValueError,'segunda amonestación'):
            totals(game,[yellow,yellow])
        with self.assertRaisesRegex(ValueError,'ya amonestado'):
            totals(game,[{**yellow,'cancelled_at':'ensayo'},second])
        self.assertEqual(totals(game,[yellow,second])['home_fair_play'],2)

    def test_tied_knockout_needs_a_valid_penalty_result(self):
        m=next(r for r in ref.FIXTURES.values() if r['phase']=='semifinal')
        row={**m,'status':'scheduled','scoring_mode':'manual','home_team_id':'X','away_team_id':'Y'}
        self.assertEqual(score_update(row,{'status':'finished','home_score':1,'away_score':1,'home_penalties':8,'away_penalties':7})['home_penalties'],8)
        for a,b in [(None,None),(4,4),(-1,4),(True,2),(6,2)]:
            with self.assertRaises(ValueError):
                score_update(row,{'status':'finished','home_score':1,'away_score':1,
                                  'home_penalties':a,'away_penalties':b})

    def test_two_team_tie_checks_goal_difference_before_head_to_head(self):
        games={'AB':(1,0,9,0),'AC':(0,1,0,0),'AD':(1,0,0,0),
               'BC':(1,0,0,0),'BD':(1,0,0,0),'CD':(0,0,0,0)}
        rows=self.group_table(games)
        self.assertEqual([row['team'] for row in rows],['A','B','C','D'])
        self.assertEqual([row['points'] for row in rows],[6,6,4,1])
        games['BD']=(20,0,0,0)
        rows=self.group_table(games)
        self.assertEqual([row['team'] for row in rows][:2],['B','A'])
        self.assertEqual({row['team']:row['against'] for row in rows}['D'],10)

    def test_three_team_tie_uses_fair_play_goals_against_and_committee(self):
        games={'AB':(0,0,1,0),'AC':(0,0,0,0),'BC':(2,2,0,0)}
        rows=self.group_table(games)
        self.assertEqual([row['team'] for row in rows],['B','C','A'])
        self.assertEqual([row['unresolved'] for row in rows],[True,True,False])
        games['AB']=(0,0,0,0)
        rows=self.group_table(games)
        self.assertEqual([row['team'] for row in rows],['A','B','C'])
        self.assertEqual([row['unresolved'] for row in rows],[False,True,True])

    @staticmethod
    def group_table(games):
        fixtures={mid:{'id':mid,'phase':'group','category_id':'u9','group_name':'A',
                       'home_team_id':mid[0],'away_team_id':mid[1]} for mid in games}
        return standings('u9','A',{mid:score(value) for mid,value in games.items()},{},fixtures)['rows']

    def test_persisted_penalties_cannot_assign_invalid_knockout(self):
        semi={'id':'s','category_id':'u9','phase':'semifinal','status':'scheduled',
              'home_source':None,'away_source':None,'home_team_id':'X','away_team_id':'Y'}
        final={**semi,'id':'f','phase':'final','home_source':'W:s','away_team_id':'Z'}
        third={**final,'id':'t','phase':'third_place','home_source':'L:s'}
        fixtures={'s':semi,'f':final,'t':third}
        result={**score((1,1,0,0)),'home_penalties':7,'away_penalties':4}
        with self.assertRaisesRegex(ValueError,'sin resultado resoluble'):
            matches_with_results(None,{'s':result},{},fixtures)
        for home,away,winner,loser in [(5,4,'X','Y'),(5,6,'Y','X')]:
            result.update(home_penalties=home,away_penalties=away)
            rows,_=matches_with_results(None,{'s':result},{},fixtures)
            self.assertEqual((rows['f']['home_team_id'],rows['t']['home_team_id']),(winner,loser))

    def test_regulated_time_is_separate_from_operational_slot(self):
        from modelo import metadata
        lengths={row['category']:(row['regulated'],row['minutes'])
                 for row in metadata()['matches'].values() if row['phase']=='Grupos'}
        self.assertEqual(lengths,{**dict.fromkeys(('u9','u10','u11','u12'),(39,45)),
                                  **dict.fromkeys(('infantil','cadete'),(43,50))})


if __name__=='__main__':
    unittest.main(verbosity=2)
