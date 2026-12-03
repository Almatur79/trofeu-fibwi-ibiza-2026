"""Committee and session guard regressions on the already prepared disposable tournament."""
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

settings=json.loads(Path(sys.argv[1]).read_text())
dsn=urlsplit(settings['db'])
assert dsn.hostname=='127.0.0.1' and dsn.path=='/trofeu_cert_regresion'
tokens={}
rpc='/sandbox/rest/v1/rpc/'
audit='/api/organizacion/roles'
state='/api/planificador/state'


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
        data=res.read()
        assert res.status==expect,(path,res.status,data[:150])
        return json.loads(data) if data else None


for role in ('admin','superadmin','competition'):
    a=settings['accounts'][role]
    tokens[role]=call('/sandbox/auth/v1/token',body={k:a[k] for k in ('email','password')})['access_token']

before=call(state,'admin')
call(state,expect=401)
call('/api/planificador/change','competition',{'action':'publish','confirm':True,'revision':before['revision']},403)
sort=rpc+'confirm_group_qualification'
call(sort,'competition',{'p_category_id':'u9'},403)
call(sort,'admin',{'p_category_id':'otro-deporte'},400)
call(sort,'admin',{'p_category_id':'u9','p_group_name':'A','p_team_ids':None},400)
assert call(rpc+'assign_knockout_teams','admin',{'p_category_id':'u9'})>0
acta=next(m for m in call('/sandbox/rest/v1/matches') if m['phase']=='semifinal' and m['status']=='live')
reopen=rpc+'reopen_match_score'
request={'p_match_id':acta['id'],'p_updated_at':acta['updated_at'],'p_reason':'ENSAYO de guarda'}
call(reopen,'competition',request,403)
call(reopen,'admin',{**request,'p_reason':''},422)
call(reopen,'admin',{**request,'p_match_id':'partido-inexistente'},400)
call(reopen,'admin',request,422)
assert before['revision']==call(state,'admin')['revision']

role={'user_id':settings['accounts']['competition']['id'],'role':'competition'}
call(audit,'superadmin',{**role,'grant':False})
try:
    call(state,'competition',expect=403)
finally:
    call(audit,'superadmin',{**role,'grant':True})
call(state,'competition')
call('/sandbox/auth/v1/logout','competition',{},204)
call(state,'competition',expect=401)
print('Guardas integradas: clasificación, reapertura, rol revocado con token existente y cierre de sesión verificados.')
