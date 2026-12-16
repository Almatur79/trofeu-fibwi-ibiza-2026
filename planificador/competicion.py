"""Marcadores de pruebas, clasificación y resolución de cruces."""
from collections import defaultdict
from datetime import datetime, timezone

from modelo import MATCHES, rest_rows

# Indexed by the group of the second-place team confirmed by the Committee.
U11_BEST_SECOND = 'u11-best-second'
U11_SEMIFINAL_SOURCES = {
    '1H': ('1A','1A','1A'),
    '1V': ('1B','2B','2C'),
    '2H': ('2A','1B','1B'),
    '2V': ('1C','1C','1C'),
}


def u11_groups(fixtures):
    groups=defaultdict(set)
    for row in fixtures.values():
        if row['category_id']=='u11' and row['phase']=='group':
            groups[row['group_name']].update((row['home_team_id'],row['away_team_id']))
    if 'C' not in groups:
        return None
    sizes={key:len(teams) for key,teams in groups.items()}
    if (sizes not in ({'A':5,'B':4,'C':4},{'A':5,'B':5,'C':4})
            or any(None in teams for teams in groups.values())
            or len(set().union(*groups.values()))!=sum(sizes.values())):
        raise ValueError('Inventario de grupos Sub-11 incoherente.')
    return groups


def source_options(source):
    if source and source.startswith('BR:'):
        return tuple(source[3:].split('|'))
    return (source,)


SCORE_KEYS={'home_score','away_score','home_fair_play','away_fair_play','home_penalties','away_penalties','status','scoring_mode','updated_at'}

def valid_shootout(home,away):
    return (all(type(score) is int and 0<=score<=99 for score in (home,away))
            and home!=away and (max(home,away)<=5 or abs(home-away)==1))


def standings(c,g,scores,official,fixtures=None):
    fixtures=MATCHES if fixtures is None else fixtures
    games=[m for m in fixtures.values() if m['phase']=='group' and (m['category_id'],m['group_name'])==(c,g)]
    members=sorted({m[side] for m in games for side in ('home_team_id','away_team_id')})
    finished=[m for m in games if scores.get(m['id'],{}).get('status')=='finished']
    complete=bool(games) and len(finished)==len(games)
    def stats(team,subset):
        values=dict(points=0,gd=0,against=0,fp=0,played=0)
        for m in finished:
            a,b=m['home_team_id'],m['away_team_id']
            if a not in subset or b not in subset or team not in (a,b):
                continue
            r=scores[m['id']]
            own='home' if a==team else 'away'
            other='away' if own=='home' else 'home'
            x,y=r[own+'_score'],r[other+'_score']
            values['played']+=1
            values['points']+=3 if x>y else int(x==y)
            values['gd']+=max(-9,min(9,x-y))
            values['against']+=min(y,x+9)
            values['fp']+=r.get(own+'_fair_play') or 0
        return values
    full={t:stats(t,members) for t in members}
    tiers=defaultdict(list)
    for t in members:
        tiers[full[t]['points']].append(t)
    rows=[]
    for _,tier in sorted(tiers.items(),reverse=True):
        mini={t:stats(t,tier) for t in tier}
        def criteria(t):
            f,m=full[t],mini[t]
            return ((f['gd'],m['points'],-f['fp'],-f['against']) if len(tier)==2
                    else (m['points'],m['gd'],-f['fp'],-m['against']))
        keys=defaultdict(list)
        for t in tier:
            keys[criteria(t)].append(t)
        for _,tied in sorted(keys.items(),reverse=True):
            rank_start=len(rows)+1
            rows.extend({'team':t,**full[t],'unresolved':len(tied)>1,'tie_group':rank_start} for t in tied)
    ids=official.get(c+'-'+g)
    if complete and ids:
        order={t:n for n,t in enumerate(ids)}
        if len(ids)!=len(rows) or order.keys()!=set(members):
            raise ValueError(f'Confirmación de clasificación incoherente: {c}/{g}')
        rows.sort(key=lambda r:order[r['team']])
        for r in rows:
            r['unresolved']=False
    return {'category':c,'group':g,'complete':complete,'rows':rows}

def matches_with_results(book,scores,official,fixtures=None):
    if fixtures is None:
        fixtures={r['id']:r for r in rest_rows('matches',book)}
    rows={mid:{**row,**scores.get(mid,{})} for mid,row in fixtures.items()}
    layout=u11_groups(fixtures)
    group_keys=sorted({(row['category_id'],row['group_name']) for row in fixtures.values() if row['phase']=='group'})
    groups={key:standings(*key,rows,official,fixtures) for key in group_keys}
    branch=None
    if layout is not None:
        semifinals=[(r['home_source'],r['away_source']) for r in rows.values()
                    if r['category_id']=='u11' and r['phase']=='semifinal']
        if sorted(semifinals,key=repr)!=[('SF:1H','SF:1V'),('SF:2H','SF:2V')]:
            raise ValueError('Las semifinales Sub-11 requieren las dos parejas de orígenes oficiales.')
        for row in rows.values():
            if row['category_id']=='u11' and row['phase']=='consolation':
                sources=(row['home_source'],row['away_source'])
                if not all(sources) or not any(source.startswith('BR:') for source in sources):
                    raise ValueError('La consolación Sub-11 requiere orígenes explícitos y su rama A/B/C.')
        decision=u11_second(groups,official.get(U11_BEST_SECOND))
        if decision['group']:
            branch='ABC'.index(decision['group'])
    visiting=set()
    completed=set()

    def assign(mid):
        if mid in completed:
            return
        if mid in visiting:
            raise ValueError(f'Dependencia eliminatoria circular: {mid}')
        visiting.add(mid)
        row=rows[mid]
        fixture=fixtures[mid]
        locked=(fixture.get('status','scheduled')!='scheduled' or fixture.get('home_score') is not None)
        if row['phase']!='group' and locked and fixture['home_team_id'] and fixture['away_team_id']:
            # A recalculation may advance other matches. Participants of an existing acta stay fixed.
            for side in ('home','away'):
                row[side+'_team_id']=fixture[side+'_team_id']
        elif row['phase']!='group':
            for side in ('home','away'):
                source=row[side+'_source']
                if source:
                    row[side+'_team_id']=resolved(row['category_id'],source)
        if row['phase']!='group' and row['home_team_id'] and row['home_team_id']==row['away_team_id']:
            raise ValueError(f'El mismo equipo ocupa ambos lados del cruce: {mid}')
        visiting.remove(mid)
        completed.add(mid)

    def resolved(c,source):
        if source.startswith(('SF:','BR:')):
            if c!='u11' or layout is None:
                raise ValueError('Origen condicional fuera del cuadro oficial Sub-11.')
            if source.startswith('SF:'):
                options=U11_SEMIFINAL_SOURCES.get(source[3:],())
            else:
                options=source_options(source)
            if len(options)!=3 or any(not item or item.startswith(('SF:','BR:')) for item in options):
                raise ValueError(f'Tres orígenes condicionales explícitos requeridos: {source}')
            alternatives=[resolved(c,item) for item in options]
            return alternatives[branch] if branch is not None else None
        if ':' in source:
            kind,mid=source.split(':',1)
            match=rows.get(mid)
            if kind not in ('W','L') or not match or match['category_id']!=c:
                raise ValueError(f'Origen eliminatorio incoherente: {c}/{source}')
            assign(mid)
            if match['status']!='finished':
                return None
            a,b=match['home_score'],match['away_score']
            if type(a) is int and type(b) is int and a==b:
                a,b=match.get('home_penalties'),match.get('away_penalties')
                if not valid_shootout(a,b):
                    raise ValueError(f'Eliminatoria finalizada sin resultado resoluble: {mid}')
            if type(a) is not int or type(b) is not int or a==b:
                raise ValueError(f'Eliminatoria finalizada sin resultado resoluble: {mid}')
            win='home' if a>b else 'away'
            side=win if kind=='W' else ('away' if win=='home' else 'home')
            return match[side+'_team_id']
        group=groups.get((c,source[-1:]))
        digits=source[:-1]
        if not group or not digits.isascii() or not digits.isdigit() or not 1<=int(digits)<=len(group['rows']):
            raise ValueError(f'Origen de grupo incoherente: {c}/{source}')
        rank=int(digits)-1
        if group['complete'] and not group['rows'][rank]['unresolved']:
            return group['rows'][rank]['team']
        return None
    for mid in rows:
        assign(mid)
    return rows,groups


U11_COEFFICIENTS=(('points',1),('gd',1),('fp',-1),('against',-1))


def u11_second(groups,choice=None):
    """Compare exact coefficients; a Committee decision can only settle a complete tie."""
    tables=[groups.get(('u11',group)) for group in 'ABC']
    if any(not table or not table['complete'] or len(table['rows'])<2
           or any(row['unresolved'] for row in table['rows'][:2]) for table in tables):
        return {'status':'pending','group':None,'team':None,'criterion':None,'candidates':[],'tied':[]}
    candidates=[{'group':group,**table['rows'][1]} for group,table in zip('ABC',tables)]
    if any(row['played']<=0 for row in candidates):
        raise ValueError('Un segundo Sub-11 no tiene partidos computables.')
    tied=candidates
    criterion=None
    for key,direction in U11_COEFFICIENTS:
        best=tied[0]
        for row in tied[1:]:
            if direction*(row[key]*best['played']-best[key]*row['played'])>0:
                best=row
        tied=[row for row in tied if row[key]*best['played']==best[key]*row['played']]
        if len(tied)==1:
            criterion=key
            break
    winner=tied[0] if criterion else None
    status='automatic' if winner else 'draw_required'
    if winner is None and isinstance(choice,dict):
        reference=choice.get('reference')
        if isinstance(reference,str) and 5<=len(reference.strip())<=200:
            winner=next((row for row in tied if (row['group'],row['team'])==
                         (choice.get('group'),choice.get('team'))),None)
            if winner:
                criterion,status='draw','committee'
    return {'status':status,'group':winner['group'] if winner else None,
            'team':winner['team'] if winner else None,'criterion':criterion,
            'candidates':[{key:row[key] for key in ('group','team','played','points','gd','fp','against')}
                          for row in candidates],
            'tied':[row['team'] for row in tied] if not criterion or criterion=='draw' else []}


def confirmed_u11_branch(groups,choice):
    automatic=u11_second(groups)
    if automatic['status']=='pending':
        raise ValueError('Los tres grupos Sub-11 deben tener primero y segundo resueltos.')
    if automatic['status']!='draw_required':
        raise ValueError('La clasificación automática no requiere sorteo.')
    drawn=u11_second(groups,choice)
    if drawn['status']!='committee':
        raise ValueError('Registra la referencia del sorteo y un equipo del empate exacto.')
    return 'ABC'.index(drawn['group'])


def score_update(current,body):
    if current['status']=='finished':
        raise ValueError('El resultado finalizado está protegido.')
    values={k:body.get(k,current.get(k)) for k in SCORE_KEYS-{'updated_at'}}
    state=values['status']
    states={'scheduled':{'scheduled','live','finished','suspended','cancelled'},
            'live':{'live','halftime','finished','suspended','cancelled'},
            'halftime':{'halftime','live','finished','suspended','cancelled'},
            'suspended':{'suspended','live','cancelled'},'cancelled':set()}
    if not isinstance(state,str) or state not in states.get(current['status'],set()):
        raise ValueError('Transición de estado inválida.')
    mode=values['scoring_mode']
    if mode not in ('manual','events'):
        raise ValueError('Modo de marcador inválido.')
    if mode!=current['scoring_mode'] and (current['status']!='scheduled' or state!='live' or mode!='events' or current['home_score'] is not None):
        raise ValueError('El modo de acta se fija al iniciar el partido.')
    if mode=='events' and any(values[k]!=(current.get(k) or 0) for k in ('home_score','away_score','home_fair_play','away_fair_play')):
        raise ValueError('El acta calcula los goles y las tarjetas automáticamente.')
    for key in ('home_score','away_score','home_fair_play','away_fair_play','home_penalties','away_penalties'):
        n=values[key]
        if n is not None and (type(n) is not int or not 0<=n<=99):
            raise ValueError('Marcador, Fair Play o penaltis inválidos.')
    a,b=values['home_score'],values['away_score']
    if (a is None)!=(b is None) or (state in ('live','halftime','finished') and a is None):
        raise ValueError('Introduce ambos marcadores.')
    if (a is not None or state in ('live','halftime','finished')) and (not current['home_team_id'] or not current['away_team_id']):
        raise ValueError('Los cruces siguen pendientes de clasificación.')
    x,y=values['home_penalties'],values['away_penalties']
    if current['phase']=='group' or a!=b:
        values['home_penalties']=values['away_penalties']=None
    elif state=='finished' and not valid_shootout(x,y):
        raise ValueError('La eliminatoria empatada requiere una tanda válida.')
    values['updated_at']=datetime.now(timezone.utc).isoformat()
    return values
