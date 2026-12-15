"""Write provisional test events in preproduction, pending SQL rollback."""
from concurrent.futures import ThreadPoolExecutor
import os
import sys
from threading import Barrier
from urllib.parse import urlencode

from aprovisionar import APP_FIELDS, CheckFailed, RENDER, get_config, http, inventory, login, require
from certificar import close, session, unlock

RPC = '/sandbox/rest/v1/rpc/'
PREFIX = 'cert-20261215-acta-'


def main():
    key, invitation, phrase = get_config(os.environ.pop('TROFEU_PREPROD_AUTH_INPUT',''))
    del key
    accounts = unlock(phrase)
    del phrase
    public = session(invitation)
    before,_ = inventory(public)
    games = {}
    for match in sorted(before,key=lambda row:row['id']):
        if match['phase']=='group' and match['home_team_id'] and match['away_team_id']:
            games.setdefault(match['pitch_id'],match)
    require(set(games)==set(APP_FIELDS.values()),'Se necesita un encuentro de grupo por cada pista.')
    require(all(m['status']=='scheduled' and m['home_score'] is None and m['away_score'] is None for m in before),
            'Hay resultados o actas en curso. Se cancela el ensayo.')
    operators = [a for a in accounts if a['role']=='field_operator']
    admins = [a for a in accounts if a['role']=='admin']
    require(len(operators)==9 and len(admins)==2,'Dotación de actas inesperada.')
    def change(opener,headers,row,state,expected=200):
        return http(opener,RENDER,RPC+'operator_match_status',headers=headers,
                    value={'p_match_id':row['id'],'p_updated_at':row['updated_at'],'p_status':state},
                    status=expected,stage='Transición de acta provisional')

    opened = Barrier(9)
    def score(account):
        row = games[APP_FIELDS[account['pitch_id']]]
        browser = session(invitation)
        headers = login(browser,account)
        opened.wait(30)
        current = change(browser,headers,row,'live')
        require(current['status']=='live','El acta no entró en directo.')
        body = {'p_match_id':row['id'],'p_team_id':row['home_team_id'],'p_event_type':'goal',
                'p_minute':4,'p_request_id':PREFIX+row['id']}
        first = http(browser,RENDER,RPC+'operator_add_event',headers=headers,value=body,stage='Registrar gol de prueba')
        close(browser,headers)
        # Discard the first client and recover with a new TLS session and bearer.
        browser = session(invitation)
        headers = login(browser,account)
        try:
            repeated = http(browser,RENDER,RPC+'operator_add_event',headers=headers,value=body,stage='Reenviar el mismo gol')
            require(first==repeated and repeated['actor']==account['user_id'],'El reenvío duplicó o cambió el acontecimiento.')
            path='/sandbox/rest/v1/match_events?'+urlencode({'match_id':'eq.'+row['id']})
            events=http(browser,RENDER,path,headers=headers,stage='Comprobar persistencia del acta')
            require(len(events)==1 and events[0]['id']==body['p_request_id'],'Se esperaba un solo gol persistido por pista.')
        finally:
            close(browser,headers)
        return row['id']

    with ThreadPoolExecutor(max_workers=9) as pool:
        ids = list(pool.map(score,operators))
    require(len(set(ids))==9,'Se repitió una pista durante el ensayo.')
    rows,_ = inventory(public)
    mid=ids[0]
    target=next(m for m in rows if m['id']==mid)
    race=Barrier(2)
    def halftime(account):
        browser = session(invitation)
        headers = login(browser,account)
        try:
            race.wait(30)
            result=change(browser,headers,target,'halftime',expected=(200,409))
            return result.get('status')=='halftime'
        finally:
            close(browser,headers)

    with ThreadPoolExecutor(max_workers=2) as pool:
        winners=list(pool.map(halftime,admins))
    require(sum(winners)==1,'Las dos escrituras simultáneas no resolvieron el conflicto de revisión.')
    after,_=inventory(public)
    unchanged=lambda m: (m['id'],m['kickoff_at'],m['pitch_id'],m['home_team_id'],m['away_team_id'],m['home_source'],m['away_source'])
    require(sorted(map(unchanged,after))==sorted(map(unchanged,before)),'Cambió el calendario aprobado.')
    print('Nueve actas escritas en paralelo, nueve reenvíos sin duplicados y un conflicto administrativo resuelto.',flush=True)
    print('Agendas y cruces intactos. Pendiente aplicar y verificar la reversión de marcadores provisionales.',flush=True)


if __name__=='__main__':
    os.umask(0o077)
    try:
        main()
    except CheckFailed as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Fallo interno. Se omitió el diagnóstico privado.')
