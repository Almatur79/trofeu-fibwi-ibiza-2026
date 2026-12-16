"""Audit the submitted calendar without changing its rows or schedules."""
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations, product
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]/'planificacion'/'estudio'))
from escenarios import travel_time
CATEGORIES = {'9':'u9','10':'u10','11':'u11','12':'u12','I':'infantil','D':'cadete'}
FIELDS = {
    'CC':('Can Cantó','canto-0'), 'P':('Portmany','antoni'),
    'X1':('Putxet 1','putxet1'), 'X2':('Putxet 2','putxet2'),
    'J':('Sant Josep','josep-0'), 'R1':('Sant Rafel 1','rafel1'),
    'R2':('Sant Rafel 2','rafel2'), 'K1':('Kiko Serra 1','kiko1'),
    'K2':('Kiko Serra 2','kiko2'),
}
SITES = dict(zip(FIELDS, ('canto','antoni','putxet','putxet','josep','rafel','rafel','kiko','kiko')))
SITE_BY_PITCH = {pitch:SITES[code] for code,(_,pitch) in FIELDS.items()}
TZ = ZoneInfo('Europe/Madrid')
WINDOWS = {27:[(870,1080)],28:[(540,810),(930,1200)],29:[(540,810),(930,1110)]}
PHASES = {'S':'semifinal','T':'third_place','F':'final','C':'consolation'}


def load():
    names = dict(line.split(' ',1) for line in (ROOT/'equipos.txt').read_text().splitlines())
    teams = {}
    groups = {}
    for line in (ROOT/'grupos.txt').read_text().splitlines():
        code,group,*members = line.split()
        cat = CATEGORIES[code]
        group_ids = []
        for member in members:
            tid = f'{cat}-{member.lower()}'
            assert tid not in teams
            teams[tid] = dict(id=tid,category_id=cat,group_name=group,name=names[member])
            group_ids.append(tid)
        groups[cat,group] = group_ids

    fixtures = {}
    for line in (ROOT/'datos.txt').read_text().splitlines():
        if line.startswith('#'):
            continue
        if line.isdigit():
            day = int(line)
            continue
        field,hour,code,kind,home,away = line.split()
        cat = CATEGORIES[code]
        group_game = kind in ('A','B') or (kind=='C' and not home[0].isdigit())
        phase = 'group' if group_game else PHASES[kind[0]]
        rownum = len(fixtures)+1
        mid = f'{cat}-sf{kind[-1]}' if phase=='semifinal' else f'oficial-{rownum:03}'
        assert mid not in fixtures
        when = datetime.fromisoformat(f'2026-12-{day}T{hour}:00').replace(tzinfo=TZ)
        venue,pitch = FIELDS[field]
        row = dict(id=mid,category_id=cat,phase=phase,group_name=kind if group_game else None,
                   kickoff_at=when.isoformat(),venue=venue,pitch_id=pitch,
                   home_team_id=None,away_team_id=None,home_source=None,away_source=None)
        for side,source in (('home',home),('away',away)):
            if group_game:
                row[side+'_team_id'] = f'{cat}-{source.lower()}'
            elif cat=='u11' and phase=='semifinal':
                row[side+'_source'] = 'SF:'+kind[-1]+('H' if side=='home' else 'V')
            elif '|' in source:
                row[side+'_source'] = 'BR:'+source
            elif source[0] in 'WL':
                row[side+'_source'] = source[0]+':'+cat+'-sf'+source[1]
            else:
                row[side+'_source'] = source
        f11 = cat in ('infantil','cadete')
        duration = max(50 if f11 else 45, (43 if f11 else 39)
                       + (0 if group_game else 12 if phase=='final' else 8))
        fixtures[mid] = (row,rownum,day,when.hour*60+when.minute,duration,home,away)
    return teams,groups,fixtures


def audit(teams,groups,fixtures):
    issues = {}
    scenarios = {}
    def issue(code,ids,detail=''):
        key = (code,tuple(sorted(fixtures[mid][1] for mid in ids)),detail)
        issues[key] = dict(codigo=code,filas=key[1],detalle=detail)

    pairs = defaultdict(Counter)
    group_finishes = defaultdict(list)
    lanes = defaultdict(list)
    site_days = defaultdict(lambda: defaultdict(list))
    for mid,(row,_,day,start,length,home,away) in fixtures.items():
        key = row['category_id'],row['group_name']
        if row['phase']=='group':
            pair = frozenset((row['home_team_id'],row['away_team_id']))
            if len(pair)!=2 or not pair<=set(groups[key]):
                issue('equipo_fuera_grupo',[mid])
            pairs[key][pair] += 1
            group_finishes[key].append((day,start+length,mid))
        pitch = row['pitch_id']
        site = SITE_BY_PITCH[pitch]
        lanes[day,pitch].append((start,length,mid))
        line = row['group_name'] if key[0] in ('infantil','cadete') and row['phase']=='group' else None
        site_days[key[0],line,day][site].append(mid)
        if not any(lo<=start and start+length<=hi for lo,hi in WINDOWS[day]):
            issue('fuera_franja',[mid],f'{row["kickoff_at"]} + {length} min')
        if row['phase']=='final' and row['pitch_id'] not in {'putxet1','putxet2','antoni','josep-0'}:
            issue('sede_final',[mid],row['venue'])
        for source in (home,away):
            if row['phase']=='group':
                continue
            if re.fullmatch('[WL][12]',source):
                parent = f'{row["category_id"]}-sf{source[1]}'
                if parent not in fixtures:
                    issue('referencia_inexistente',[mid],source)
                elif fixtures[parent][3]+fixtures[parent][4]>start:
                    issue('dependencia_solapada',[parent,mid])
            else:
                for option in source.split('|'):
                    if (not re.fullmatch('[1-5][ABC]',option)
                        or int(option[0])>len(groups.get((row['category_id'],option[1]),()))):
                        issue('rango_inexistente',[mid],option)
    for key,members in groups.items():
        for pair in combinations(members,2):
            if pairs[key][frozenset(pair)]!=1:
                issue('pareja_de_grupo_no_unica',[],f'{key}: {pair} × {pairs[key][frozenset(pair)]}')
    for mid,(row,_,day,start,_,home,away) in fixtures.items():
        if row['phase']=='group':
            continue
        required = {token[1] for source in (home,away) for token in source.split('|')
                    if re.fullmatch('[1-5][ABC]',token)}
        if row['category_id']=='u11' and any('|' in s for s in (home,away)):
            required.update('ABC')
        for group in sorted(required):
            for prior_day,end,parent in group_finishes[row['category_id'],group]:
                if (prior_day,end)>(day,start):
                    issue('grupo_aun_en_juego',[parent,mid])
    for (cat,line,day),sites in list(site_days.items()):
        if len(sites)>1:
            issue('categoria_o_grupo_en_varias_sedes',[mid for mids in sites.values() for mid in mids],str((cat,line,day)))
        following = site_days.get((cat,line,day+1),{})
        for repeated in sorted(sites.keys() & following.keys()):
            issue('sede_repetida_dias_consecutivos',sites[repeated]+following[repeated],str((cat,line,repeated)))
    for lane in lanes.values():
        for (start,length,mid),(following,_,other) in combinations(sorted(lane),2):
            gap = following-start-length
            if gap<5:
                issue('campo_solapado' if gap<0 else 'calentamiento_campo',[mid,other],f'{gap} min libres')

    special={(t['category_id'],t['name']):team for team,t in teams.items()}
    # A rank can be occupied by any member of its group. On a given bracket path,
    # different ranks are distinct, and the winner and loser of one semifinal differ.
    for branch in range(3):
        scenarios['ABC'[branch]] = []
        consolation_pairs = defaultdict(list)
        for outcomes in product((0,1), repeat=2):
            semis = {}
            paths = defaultdict(list)
            for mid,(row,_,day,start,length,home,away) in fixtures.items():
                cat = row['category_id']
                tokens = [s.split('|')[branch] if '|' in s else s for s in (home,away)]
                if row['phase']=='semifinal':
                    semis[mid] = tokens
            for mid,(row,num,day,start,length,home,away) in fixtures.items():
                cat = row['category_id']
                if row['phase']=='group':
                    for team in (row['home_team_id'],row['away_team_id']):
                        paths[team].append((day,start,length,mid,'*'))
                    continue
                tokens = [s.split('|')[branch] if '|' in s else s for s in (home,away)]
                for i,token in enumerate(tokens):
                    if re.fullmatch('[WL][12]',token):
                        index = int(token[1])-1
                        tokens[i] = semis[f'{cat}-sf{index+1}'][outcomes[index] ^ int(token[0]=='L')]
                if tokens[0]==tokens[1]:
                    issue('equipo_contra_si_mismo',[mid],str(tokens))
                if row['phase']=='consolation' and outcomes==(0,0):
                    consolation_pairs[cat,tuple(sorted(tokens))].append(mid)
                if cat=='u11' and row['phase'] in ('semifinal','consolation') and outcomes==(0,0):
                    scenarios['ABC'[branch]].append(dict(fila=num,local=tokens[0],visitante=tokens[1]))
                for token in sorted(set(tokens)):
                    for team in groups[cat,token[1]]:
                        paths[team].append((day,start,length,mid,token))
            for team,path in paths.items():
                cat = teams[team]['category_id']
                turn = 50 if cat in ('infantil','cadete') else 45
                for rank in sorted({entry[4] for entry in path}-{'*'} or {'*'}):
                    route = sorted(r for r in path if r[4] in (rank,'*'))
                    for day,n in Counter(r[0] for r in route).items():
                        if n>3:
                            issue('maximo_diario_posible',[r[3] for r in route if r[0]==day],team)
                    for (day,start,length,mid,_),(next_day,following,_,other,_) in zip(route,route[1:]):
                        if day!=next_day:
                            continue
                        gap = following-start-length
                        first_site = SITE_BY_PITCH[fixtures[mid][0]['pitch_id']]
                        second_site = SITE_BY_PITCH[fixtures[other][0]['pitch_id']]
                        if gap<turn+5:
                            kind = 'descanso_confirmado' if all(fixtures[m][0]['phase']=='group' for m in (mid,other)) else 'descanso_posible'
                            issue(kind,[mid,other],f'{team}: {gap} min')
                        if first_site!=second_site and gap<travel_time(first_site,second_site)+5:
                            issue('traslado_insuficiente',[mid,other],f'{team}: {gap} min')
                if team==special.get(('u11','CE Cide')):
                    for day,start,length,mid,_ in path:
                        if day==29 and start==930:
                            issue('cide_1530',[mid],team)
            for a,b in product(paths[special.get(('u11','CD Génova'))],paths[special.get(('cadete','CD Génova'))]):
                if a[0]==b[0]:
                    first,second = sorted((a,b))
                    first_site = SITE_BY_PITCH[fixtures[first[3]][0]['pitch_id']]
                    second_site = SITE_BY_PITCH[fixtures[second[3]][0]['pitch_id']]
                    if second[1] < first[1]+first[2]+travel_time(first_site,second_site)+5:
                        issue('genova_solapamiento_o_sin_margen',[first[3],second[3]])
        for mids in consolation_pairs.values():
            if len(mids)>1:
                issue('consolacion_repetida',mids)
    return dict(partidos=len(fixtures),equipos=len(teams),categorias=len(CATEGORIES),
                campos=len(FIELDS),por_dia=dict(sorted(Counter(r[2] for r in fixtures.values()).items())),
                incidencias_por_tipo=dict(sorted(Counter(x[0] for x in issues).items())),
                incidencias=sorted(issues.values(),key=lambda x:(x['codigo'],x['filas'],x['detalle'])),sub11=scenarios)


if __name__=='__main__':
    teams,groups,fixtures = load()
    report = audit(teams,groups,fixtures)
    assert (report['partidos'],report['equipos'],report['campos'])==(140,51,9)
    print(json.dumps(report,ensure_ascii=False,indent=2))
