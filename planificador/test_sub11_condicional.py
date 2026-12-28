"""Synthetic topology only. These fixtures are never imported or published."""
from itertools import combinations
import unittest

from acta import totals
from competicion import U11_BEST_SECOND, matches_with_results, u11_second


def rehearsal():
    fixtures={}
    scores={}

    def fixture(mid,phase,home=None,away=None,group=None,category='u11',sources=(None,None)):
        fixtures[mid]=dict(id=mid,phase=phase,category_id=category,group_name=group,
                          home_team_id=home,away_team_id=away,home_source=sources[0],away_source=sources[1],
                          status='scheduled',home_score=None,away_score=None,home_penalties=None,away_penalties=None)

    for label,count in zip('ABC',(5,4,4)):
        teams=[f'{label}{i+1}' for i in range(count)]
        for home,away in combinations(teams,2):
            mid=f'{home}-{away}'
            fixture(mid,'group',home,away,label)
            scores[mid]={'status':'finished','home_score':1,'away_score':0}

    sources={
        'semi1':('semifinal','SF:1H','SF:1V'),
        'semi2':('semifinal','SF:2H','SF:2V'),
        'final':('final','W:semi1','W:semi2'),
        'bronze':('third_place','L:semi1','L:semi2'),
        'conso1':('consolation','BR:3A|3B|3C','BR:4B|4C|4A'),
        'conso2':('consolation','BR:2B|2C|2A','BR:4C|4A|4B'),
    }
    for mid,(phase,home,away) in sources.items():
        fixture(mid,phase,sources=(home,away))

    other=[]
    for category,count in zip(('u9','u10','u12','infantil','cadete'),(8,8,8,7,7)):
        pairs=list(combinations((f'{category}-{i}' for i in range(count)),2))
        other.append([(category,home,away) for home,away in pairs])
    first=[row for block in other for row in block[:7]]
    remaining=[row for block in other for row in block[7:]]
    for i,(category,home,away) in enumerate((first+remaining)[:112]):
        fixture(f'another-{i}','group',home,away,'A',category)
    return fixtures,scores


class Sub11Tests(unittest.TestCase):
    def setUp(self):
        self.fixtures,self.scores=rehearsal()

    def calculate(self,choice=None):
        return matches_with_results(None,self.scores,choice or {},self.fixtures)

    @staticmethod
    def pairs(rows,mids):
        return [(rows[mid]['home_team_id'],rows[mid]['away_team_id']) for mid in mids]

    def test_inventory_and_wait_for_committee(self):
        self.scores.pop('C1-C2')
        rows,groups=self.calculate()
        self.assertEqual(len(rows),140)
        self.assertEqual(len({t for row in self.fixtures.values() if row['phase']=='group'
                               for t in (row['home_team_id'],row['away_team_id'])}),51)
        self.assertEqual(len({category for category,_ in groups}),6)
        self.assertEqual([len(groups['u11',g]['rows']) for g in 'ABC'],[5,4,4])
        self.assertEqual(self.pairs(rows,('semi1','semi2','conso1','conso2')),[(None,None)]*4)

    def test_three_official_branches_and_knockout_results(self):
        expected={
            'A':([('A1','B1'),('A2','C1')],[('A3','B4'),('B2','C4')]),
            'B':([('A1','B2'),('B1','C1')],[('B3','C4'),('C2','A4')]),
            'C':([('A1','C2'),('B1','C1')],[('C3','A4'),('A2','B4')]),
        }
        for group,(semis,consolation) in expected.items():
            with self.subTest(group=group):
                self.scores.update(semi1={'status':'finished','home_score':1,'away_score':1,
                                          'home_penalties':4,'away_penalties':5},
                                   semi2={'status':'finished','home_score':2,'away_score':0})
                self.scores['A2-A5']={'status':'finished','home_score':int(group=='A'),'away_score':int(group!='A')}
                for candidate in 'BC':
                    self.scores[candidate+'2-'+candidate+'4']={'status':'finished',
                        'home_score':3 if group==candidate else 1,'away_score':0}
                rows,tables=self.calculate()
                self.assertEqual(u11_second(tables)['group'],group)
                self.assertEqual(self.pairs(rows,('semi1','semi2')),semis)
                self.assertEqual(self.pairs(rows,('conso1','conso2')),consolation)
                self.assertEqual(self.pairs(rows,('final','bronze')),
                                 [(semis[0][1],semis[1][0]),(semis[0][0],semis[1][1])])

    def test_recalculation_never_replaces_participants_of_a_started_final(self):
        self.fixtures['final'].update(status='live',home_team_id='A1',away_team_id='B1',
                                      home_score=0,away_score=0)
        self.scores.update(semi1={'status':'finished','home_score':0,'away_score':2},
                           semi2={'status':'finished','home_score':0,'away_score':2})
        rows,_=self.calculate()
        self.assertEqual(self.pairs(rows,('final',)),[('A1','B1')])

    def test_incomplete_groups_and_bad_alternative(self):
        del self.scores['C1-C2']
        _,tables=self.calculate()
        self.assertEqual(u11_second(tables)['status'],'pending')
        self.fixtures['conso1']['home_source']='BR:3A|3B|99C'
        with self.assertRaisesRegex(ValueError,'Origen de grupo'):
            self.calculate()

    def test_exact_criteria_and_draw_at_different_denominators(self):
        base=(8,4,4,4)
        for criterion,a,b in (
            ('points',base,(5,3,3,3)),
            ('gd',base,(6,2,3,3)),
            ('fp',base,(6,3,4,3)),
            ('against',base,(6,3,3,4)),
            ('draw',base,(6,3,3,3)),
        ):
            with self.subTest(criterion=criterion):
                tables={}
                for g,played,values in (('A',4,a),('B',3,b),('C',3,(0,0,0,0))):
                    item=dict(zip(('points','gd','fp','against'),values))
                    tables['u11',g]={'complete':True,'rows':[{'unresolved':False},
                        {'unresolved':False,'team':g+'2','played':played,**item}]}
                result=u11_second(tables)
                if criterion=='draw':
                    self.assertEqual(result['tied'],['A2','B2'])
                    self.assertEqual(result['status'],'draw_required')
                    self.assertEqual(u11_second(tables,dict(group='C',team='C2',reference='ACTA 1'))['status'],'draw_required')
                    result=u11_second(tables,dict(group='B',team='B2',reference='ACTA 1'))
                    self.assertEqual(result['team'],'B2')
                else:
                    self.assertEqual(result['team'],'A2')
                self.assertEqual(result['criterion'],criterion)

    def test_all_group_matches_count_including_group_a_last_place(self):
        # A2 has 9/4, B2 has 6/3 but a better goal difference.
        # Removing A2's win against A5 would wrongly give B2 the place.
        self.scores['B2-B4']={'status':'finished','home_score':5,'away_score':0}
        _,tables=self.calculate()
        result=u11_second(tables)
        by_group={row['group']:row for row in result['candidates']}
        self.assertEqual((by_group['A']['points'],by_group['A']['played']),(9,4))
        self.assertEqual((by_group['B']['points'],by_group['B']['played']),(6,3))
        self.assertEqual(result['team'],'A2')
        self.assertEqual(result['criterion'],'points')

    def test_valid_awarded_result_counts_in_five_team_group_b(self):
        # A valid official 3–0 awarded to each of four opponents is a group result.
        for i in range(1,5):
            team=f'B{i}'
            mid=f'{team}-B5'
            self.fixtures[mid]=dict(self.fixtures['B1-B2'],id=mid,
                                    home_team_id=team,away_team_id='B5',
                                    status='finished',home_score=3,away_score=0)
        _,tables=self.calculate()
        by_group={row['group']:row for row in u11_second(tables)['candidates']}
        self.assertEqual((by_group['B']['points'],by_group['B']['played']),(9,4))

    def test_fair_play_penalties_are_one_two_and_three(self):
        match={'home_team_id':'A2','away_team_id':'B2'}
        yellow={'event_type':'yellow_card','team_id':'A2','player_id':'p1'}
        double={**yellow,'event_type':'second_yellow'}
        red={'event_type':'red_card','team_id':'B2','player_id':'p2'}
        self.assertEqual(totals(match,[yellow])['home_fair_play'],1)
        result=totals(match,[yellow,double,red])
        self.assertEqual((result['home_fair_play'],result['away_fair_play']),(2,3))

    def test_goal_difference_and_goals_against_cap(self):
        self.scores['A2-A5']={'status':'finished','home_score':29,'away_score':0}
        _,tables=self.calculate()
        candidate=u11_second(tables)['candidates'][0]
        self.assertEqual(candidate['gd'],10)
        a5=next(row for row in tables['u11','A']['rows'] if row['team']=='A5')
        self.assertEqual(a5['against'],12)

    def test_incomplete_or_duplicate_semifinal_mapping(self):
        self.fixtures['semi2']['home_source']='SF:1H'
        with self.assertRaisesRegex(ValueError,'dos parejas'):
            self.calculate()
