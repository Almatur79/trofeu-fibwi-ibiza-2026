"""Datos deportivos, dependencias y formatos de presentación."""
import json
from collections import defaultdict
from itertools import product
from pathlib import Path

ROOT = Path(__file__).parent
WINDOWS = [(0,900,1020),(1,540,810),(1,930,1140),(2,540,810),(2,930,1080)]
MIXED = ('putxet','josep','rafel','canto')
VENUES = dict(zip((*MIXED,'antoni','kiko'),('Es Putxet','Sant Josep','Sant Rafel','Can Cantó','Sant Antoni','Kiko Serra')))
FINAL = {'putxet','antoni','josep'}
LOCAL = {
 'cadete':{2,4,5,7,8,9}, 'infantil':{2,4,5,6,7,9,10,11},
 'u9':{1,2,3,4,6}, 'u10':{2,3,4}, 'u11':set(range(2,13)), 'u12':{3,4,7,8,9}
}
TRAVEL = 45

def load():
    data=json.loads((ROOT/'datos.json').read_text())
    matches={m['id']:m for m in data['matches']}
    teams={t['id']:t for t in data['teams']}
    groups=defaultdict(list)
    for t in teams.values():
        groups[t['category_id'],t['group_name']].append(t['id'])
    return data,matches,teams,groups

def paths(matches,teams,groups):
    bycat=defaultdict(list)
    for m in matches.values():
        bycat[m['category_id']].append(m)
    for t,team in teams.items():
        cat,group=team['category_id'],team['group_name']
        known={m['id'] for m in bycat[cat] if t in (m['home_team_id'],m['away_team_id'])}
        for rank,win in product(range(1,1+len(groups[cat,group])),(True,False)):
            src=f'{rank}{group}'
            direct=[m['id'] for m in bycat[cat] if src in (m['home_source'],m['away_source'])]
            refs={('W:' if win else 'L:')+i for i in direct}
            following=[m['id'] for m in bycat[cat] if refs.intersection((m['home_source'],m['away_source']))]
            yield t,rank,win,known.union(direct,following)

def before(a,b):
    if a['phase']=='group' and b['phase']!='group':
        return True
    return 'W:'+a['id'] in (b['home_source'],b['away_source']) or 'L:'+a['id'] in (b['home_source'],b['away_source'])

PHASE = {'group':'Grupos','semifinal':'Semifinal','final':'Final','third_place':'Tercer puesto','consolation':'Consolación'}

def clock(minutes):
    hour, minute = divmod(minutes % 1440,60)
    return f'{hour:02}:{minute:02}'
