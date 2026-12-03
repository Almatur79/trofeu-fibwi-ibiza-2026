"""Committee outcomes in the reconstructable local tournament, including rejected outcomes."""
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

settings=json.loads(Path(sys.argv[1]).read_text())
target=urlsplit(settings['db'])
assert target.hostname=='127.0.0.1' and target.path=='/trofeu_cert_regresion'
tokens={}


def call(path,role=None,body=None,expect=200):
    headers={'Authorization':'Bearer '+tokens[role]} if role else {}
    if body is not None:
        headers['Content-Type']='application/json'
    q=Request('http://127.0.0.1:3015'+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
    try:
        res=urlopen(q,timeout=12)
    except HTTPError as exc:
        res=exc
    with res:
        assert res.status==expect,(path,res.status)
        return json.load(res)


for role in ('admin','competition','superadmin'):
    a=settings['accounts'][role]
    tokens[role]=call('/sandbox/auth/v1/token',body={k:a[k] for k in ('email','password')})['access_token']
rows=call('/sandbox/rest/v1/matches')
def fixture(cat,phase='group'):
    return next(m for m in rows if m['phase']==phase and m['category_id']==cat and m['status']=='scheduled')

def request(m,cause='inferioridad'):
    return {'p_match_id':m['id'],'p_updated_at':m['updated_at'],'cause':cause,'loser':'away','reference':'RES-CERT-951'}

cad=fixture('cadete')
f7=fixture('u11')
pending=fixture('cadete','final')
path='/sandbox/rest/v1/rpc/adjudicate_match'
payload=request(cad)
call(path,'competition',payload,403)
call(path,'admin',{**payload,'cause':'sin causa'},422)
call(path,'admin',{**payload,'reference':''},422)
call(path,'admin',{**payload,'p_match_id':'partido inexistente'},400)
call(path,'admin',{**payload,'p_updated_at':''},409)
call(path,'admin',request(pending),422)
call(path,'admin',request(f7),422)
rev=call('/api/planificador/state','admin')['revision']
match=call('/api/planificador/score','admin',{'match':cad['id'],'revision':rev,
           'score':{'status':'finished','home_score':4,'away_score':1}})
out=call(path,'superadmin',{**payload,'p_updated_at':match['updated_at']})
assert (out['home_score'],out['away_score'])==(4,1)
out=call(path,'admin',request(f7,'equipacion'))
assert (out['home_score'],out['away_score'])==(3,0)
assert len([e for e in call('/api/planificador/state','admin')['history'] if 'Resolución del Comité' in e['action']])==2
print('9 escenarios de resolución comprobados. Rechazos coherentes y dos decisiones firmadas en el historial.')
