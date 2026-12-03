"""Verify the documented draw and the public projection on the disposable local API."""
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

settings=json.loads(Path(sys.argv[1]).read_text())
target=urlsplit(settings['db'])
if target.hostname!='127.0.0.1' or target.path not in ('/trofeu_fiabilidad_c','/trofeu_cert_regresion'):
    raise ValueError('Usa solo la copia local desechable de fiabilidad.')
token=None


def get(path,payload=None,expect=200):
    headers={'Authorization':'Bearer '+token} if token else {}
    if payload is not None:
        headers['Content-Type']='application/json'
    req=Request('http://127.0.0.1:3015'+path,headers=headers,
                data=json.dumps(payload).encode() if payload is not None else None)
    try:
        res=urlopen(req,timeout=12)
    except HTTPError as exc:
        res=exc
    with res:
        assert res.status==expect,(path,res.status)
        return json.load(res)


who=settings['accounts']['admin']
token=get('/sandbox/auth/v1/token',{k:who[k] for k in ('email','password')})['access_token']
rows=get('/sandbox/rest/v1/matches?category_id=eq.u11')
for m in rows:
    if m['phase']=='group' and m['group_name']=='A':
        assert m['status']=='scheduled'
        revision=get('/api/planificador/state')['revision']
        get('/api/planificador/score',{'match':m['id'],'revision':revision,
                                     'score':{'status':'finished','home_score':0,'away_score':0}})
g=next(g for g in get('/api/planificador/competition')['groups'] if g['category']=='u11' and g['group']=='A')
assert g['complete'] and all(row['unresolved'] for row in g['rows'])
ids=[r['team'] for r in g['rows']][::-1]
path='/sandbox/rest/v1/rpc/confirm_group_qualification'
input_data={'p_category_id':'u11','p_group_name':'A','p_team_ids':ids}
get(path,input_data,422)
get(path,{**input_data,'p_draw_reference':'COMITE-SORTEO-001'})
g=next(g for g in get('/api/publico')['groups'] if g['category']=='u11' and g['group']=='A')
assert g['order']==ids and not g['unresolved'] and 'COMITE-SORTEO-001' not in json.dumps(g)
assert any('COMITE-SORTEO-001' in h['action'] for h in get('/api/planificador/state')['history'])
print('Sorteo múltiple: referencia obligatoria, orden publicado y evidencia privada.')
