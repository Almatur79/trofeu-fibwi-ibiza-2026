"""Verify correction of assigned and started knockout matches over the local API."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('credentials',type=Path)
    settings=json.loads(parser.parse_args().credentials.read_text())
    target=urlsplit(settings['db'])
    if target.hostname!='127.0.0.1' or target.path not in ('/trofeu_fiabilidad_c','/trofeu_cert_regresion'):
        raise ValueError('Usa solo la copia local desechable de fiabilidad.')
    token=None

    def request(path,payload=None,expect=200):
        headers={'Authorization':'Bearer '+token} if token else {}
        if payload is not None:
            headers['Content-Type']='application/json'
        q=Request('http://127.0.0.1:3015'+path,headers=headers,
                  data=json.dumps(payload).encode() if payload is not None else None)
        try:
            res=urlopen(q,timeout=12)
        except HTTPError as exc:
            res=exc
        with res:
            data=res.read()
            assert res.status==expect,(path,res.status,data[:200])
            return json.loads(data)

    def category():
        return request('/sandbox/rest/v1/matches?category_id=eq.u9')

    def match(mid):
        return next(m for m in category() if m['id']==mid)

    def score(mid,a,b):
        rev=request('/api/planificador/state')['revision']
        return request('/api/planificador/score',{'match':mid,'revision':rev,
            'score':{'status':'finished','home_score':a,'away_score':b}})

    account=settings['accounts']['admin']
    token=request('/sandbox/auth/v1/token',{k:account[k] for k in ('email','password')})['access_token']
    games=[m for m in category() if m['phase']=='group']
    for game in games:
        score(game['id'],3,0) if game['home_team_id']<game['away_team_id'] else score(game['id'],0,3)
    brackets=[m for m in category() if m['phase'] in ('semifinal','final')]
    upcoming=next(m for m in brackets if m['phase']=='semifinal' and m['home_team_id'] and m['away_team_id'])
    group=upcoming['home_source'][-1]
    fixture=next(m for m in games if m['group_name']==group)['id']
    official=next(g for g in request('/api/planificador/competition')['groups'] if g['category']=='u9' and g['group']==group)
    rpc='/sandbox/rest/v1/rpc/'
    request(rpc+'confirm_group_qualification',{'p_category_id':'u9','p_group_name':group,
              'p_team_ids':[r['team'] for r in official['rows']]})
    current=match(fixture)
    correction={'p_match_id':fixture,'p_updated_at':current['updated_at'],'p_reason':'Acta de ensayo con revisión de dependencia'}
    request(rpc+'reopen_match_score',correction)
    assert match(upcoming['id'])['home_team_id'] is None
    assert not any(q['category_id']=='u9' and q['group_name']==group for q in request('/sandbox/rest/v1/group_qualifications'))
    current=score(fixture,current['home_score'],current['away_score'])
    assigned=match(upcoming['id'])
    assert assigned['home_team_id']==upcoming['home_team_id']
    request(rpc+'operator_match_status',{'p_match_id':assigned['id'],'p_status':'live',
              'p_updated_at':assigned['updated_at']})
    request(rpc+'reopen_match_score',{**correction,'p_updated_at':current['updated_at']},422)
    assert match(fixture)['status']=='finished'
    assert match(assigned['id'])['status']=='live'
    print('Rectificación de cruce asignado, retirada y recuperación de plaza, bloqueo con cruce iniciado: verificados.')


if __name__=='__main__':
    main()
