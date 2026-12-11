"""Synthetic topology only. These fixtures are never imported or published."""
from itertools import combinations
import unittest

from competicion import U11_BEST_SECOND, matches_with_results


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

    def calculate(self,group=None,team=None):
        official={} if group is None else {U11_BEST_SECOND:
                    dict(group=group,team=team or group+'2',reference='ACTA DE ENSAYO')}
        return matches_with_results(None,self.scores,official,self.fixtures)

    @staticmethod
    def pairs(rows,mids):
        return [(rows[mid]['home_team_id'],rows[mid]['away_team_id']) for mid in mids]

    def test_inventory_and_wait_for_committee(self):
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
                rows,_=self.calculate(group)
                self.assertEqual(self.pairs(rows,('semi1','semi2')),semis)
                self.assertEqual(self.pairs(rows,('conso1','conso2')),consolation)
                self.assertEqual(self.pairs(rows,('final','bronze')),
                                 [(semis[0][1],semis[1][0]),(semis[0][0],semis[1][1])])

    def test_wrong_team_incomplete_groups_and_bad_alternative(self):
        with self.assertRaisesRegex(ValueError,'segundo puesto'):
            self.calculate('A','A3')
        del self.scores['C1-C2']
        with self.assertRaisesRegex(ValueError,'tres grupos'):
            self.calculate('A')
        self.fixtures['conso1']['home_source']='BR:3A|3B|99C'
        with self.assertRaisesRegex(ValueError,'Origen de grupo'):
            self.calculate()

    def test_incomplete_or_duplicate_semifinal_mapping(self):
        self.fixtures['semi2']['home_source']='SF:1H'
        with self.assertRaisesRegex(ValueError,'dos parejas'):
            self.calculate()
