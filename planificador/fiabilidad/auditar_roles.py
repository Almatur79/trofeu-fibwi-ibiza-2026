"""Role and minor-data checks against the disposable integrated restart copy."""
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

settings=json.loads(Path(sys.argv[1]).read_text())
dsn=urlsplit(settings['db'])
assert dsn.hostname=='127.0.0.1' and dsn.path=='/trofeu_certificacion'
tokens={}
sport='/sandbox/rest/v1/'
org='/api/organizacion/'
checks=[]


def check(role,path,expect=200,body=None):
    headers={'Authorization':'Bearer '+tokens[role]} if role else {}
    if body is not None:
        headers['Content-Type']='application/json'
    req=Request('http://127.0.0.1:3017'+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
    try:
        res=urlopen(req,timeout=10)
    except HTTPError as exc:
        res=exc
    with res:
        data=json.load(res)
        assert res.status==expect,(role,path,res.status)
        if 'auth/v1' not in path:
            checks.append({'rol':role or 'anónimo','ruta':path.split('?')[0],'estado':res.status})
        return data


for role,who in settings['accounts'].items():
    tokens[role]=check(None,'/sandbox/auth/v1/token',body={k:who[k] for k in ('email','password')})['access_token']
rows=check(None,sport+'matches')
fixture=next(x for x in rows if x['pitch_id']=='rafel-1' and x['status']=='finished')
assert fixture['home_score']==5
events='match_events?match_id=eq.'
assert len(check('field_operator',sport+events+fixture['id']))==5
assert len(check('admin',sport+events+fixture['id']))==5
assert len(check('superadmin',sport+events+fixture['id']))==5
assert check('competition','/api/planificador/state')['canPublish'] is False
foreign=next(x for x in rows if x['phase']=='group' and x['category_id']!='u10' and x['id']!=fixture['id'] and
             x['pitch_id']!='rafel-1' and all(m['pitch_id']!='rafel-1' for m in rows
             if x['home_team_id'] in (m['home_team_id'],m['away_team_id'])))
check('field_operator',sport+events+foreign['id'],403)
check(None,sport+events+fixture['id'],401)
for role in ('communication','advertising'):
    check(role,sport+events+fixture['id'],403)
    check(role,'/api/planificador/state',403)
    check(role,org+'contenidos')
    forbidden='sponsor' if role=='communication' else 'news'
    check(role,org+'contenidos',403,{'kind':forbidden,'title':'ENSAYO','body':'Privado','published':False})
check('admin',org+'roles',403,{'role':'admin'})
check('superadmin',org+'roles',422,{'user_id':settings['accounts']['superadmin']['id'],'role':'superadmin','grant':False})
check('competition','/api/planificador/change',403,{'action':'publish','confirm':True,
                                                   'revision':check('competition','/api/planificador/state')['revision']})
check('field_operator',sport+'rpc/operator_match_status',403,{'p_match_id':foreign['id'],
      'p_status':'live','p_updated_at':foreign['updated_at']})
name='REGISTRO PRIVADO SINTÉTICO CERTIFICACIÓN'
stored=check('admin',sport+'players',201,{'team_id':foreign['home_team_id'],'shirt_number':98,'full_name':name})
url=sport+'players?team_id=eq.'+foreign['home_team_id']
check(None,url,401)
assert check('field_operator',url)==[]
assert any(x['id']==stored['id'] for x in check('admin',url))
assert name not in json.dumps(check(None,'/api/publico'),ensure_ascii=False)
print(json.dumps({'comprobaciones':checks,'acta_conservada_tras_reinicio':True,'datos_privados_publicos':False},ensure_ascii=False,indent=2))
