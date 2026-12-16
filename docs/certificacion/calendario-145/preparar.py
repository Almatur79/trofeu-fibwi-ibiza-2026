"""Parse the organizer's Excel and compare it with a read-only hosted inventory export."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'calendario-oficial'))
from validar import audit, FIELDS, TZ


CATS = dict(zip(('Benjamín Sub-9','Benjamín Sub-10','Alevín Sub-11','Alevín Sub-12','Infantil','Cadete'),
                ('u9','u10','u11','u12','infantil','cadete')))
PHASES = {'Semifinal':'semifinal','Final':'final','Tercer puesto':'third_place',
          '3rd / 4th puesto':'third_place','Consolación':'consolation'}
FIELDS_BY_LABEL = {label: pitch for label,pitch in FIELDS.values()}
NEW_TEAMS = {'u11':('u11-penya-independent','B'), 'u12':('u12-penya-independent','A')}
STRUCTURE = ('category_id','phase','group_name','kickoff_at','pitch_id','home_team_id',
             'away_team_id','home_source','away_source')
SEMI = {'1H':'1A|1A|1A','1V':'1B|2B|2C','2H':'2A|1B|1B','2V':'1C|1C|1C'}


def sport_source(value, cat):
    if '\n' in value:
        choices = {}
        for line in value.splitlines():
            match = re.fullmatch(r'([1-5])\.º grupo ([ABC]) \(si mejor 2\.º es ([ABC])\)',line)
            if not match or match[3] in choices:
                raise ValueError(f'Condición ambigua: {line}')
            choices[match[3]]=match[1]+match[2]
        return 'BR:'+'|'.join(choices[branch] for branch in 'ABC')
    if match:=re.fullmatch(r'([1-5])\.?º (?:grupo ([ABC])|clasificado)',value):
        return match[1]+(match[2] or 'A')
    if match:=re.fullmatch(r'(Ganador|Perdedor) de ([a-z0-9]+)-sf([12])',value,re.I):
        aliases={'bs9':'u9','bs10':'u10'}
        if aliases.get(match[2].lower(),match[2].lower())!=cat:
            raise ValueError(f'Dependencia entre categorías: {value}')
        return ('W' if match[1]=='Ganador' else 'L')+':'+cat+'-sf'+match[3]
    raise ValueError(f'Origen no reconocido: {value}')


def compact(source):
    if source.startswith('SF:'):
        return SEMI[source[3:]]
    if source.startswith('BR:'):
        return source[3:]
    if source.startswith(('W:','L:')):
        return source[0]+source[-1]
    return source


def assemble(workbook, baseline):
    old={m['id']: {**m,'kickoff_at':datetime.fromisoformat(m['kickoff_at']).astimezone(TZ).isoformat()} for m in baseline['matches']}
    teams={t['id']:t for t in baseline['teams']}
    for cat,(tid,group) in NEW_TEAMS.items():
        teams[tid]=dict(id=tid,category_id=cat,group_name=group,name='AD Penya Independent')
    team_ids={(t['category_id'],t['name']):t['id'] for t in teams.values()}
    groups={}
    for t in teams.values():
        groups.setdefault((t['category_id'],t['group_name']),[]).append(t['id'])
    assert sorted(map(len,[groups['u11',g] for g in 'ABC']))==[4,5,5]
    assert all(len(groups['u12',g])==5 for g in 'AB')
    pending=[]
    for number,day,venue,hour,category,kind,home,away in list(workbook['Calendario'].values)[1:]:
        cat=CATS[category]
        group=kind[-1] if kind.startswith('Grupo ') else 'A' if kind=='Grupos' else None
        phase='group' if group else PHASES[kind]
        when=datetime.fromisoformat(f'2026-12-{day}T{hour}:00').replace(tzinfo=TZ)
        row=dict(category_id=cat,phase=phase,group_name=group,kickoff_at=when.isoformat(),venue=venue,
                 pitch_id=FIELDS_BY_LABEL[venue],home_team_id=None,away_team_id=None,home_source=None,away_source=None)
        if group:
            for side,value in [('home',home),('away',away)]:
                row[side+'_team_id']=team_ids[cat,value]
        elif cat=='u11' and phase=='semifinal':
            official={
                ('Kiko Serra 1','1.º grupo A','Mejor 2.º (si B/C); 1.º B (si A)'):('SF:1H','SF:1V'),
                ('Kiko Serra 2','1.º B (si mejor 2.º B/C); 2.º A (si A)','1.º grupo C'):('SF:2H','SF:2V')}
            row['home_source'],row['away_source']=official[venue,home,away]
        else:
            row['home_source'],row['away_source']=sport_source(home,cat),sport_source(away,cat)
        pending.append((number,row,(day,when.hour*60+when.minute),home,away))
    assert len(pending)==145 and len(teams)==53
    unused=set(old)
    mapped={}
    identity=lambda r: tuple(r[k] for k in STRUCTURE if k not in ('kickoff_at','pitch_id'))
    slot=lambda r: tuple(r[k] for k in ('category_id','phase','kickoff_at','pitch_id'))
    for key in (identity,slot):
        for number,row,*_ in pending:
            if number in mapped:
                continue
            hits=[mid for mid in sorted(unused) if key(old[mid])==key(row)]
            if key is slot and not hits and row['phase']=='consolation':
                hits=[mid for mid in sorted(unused) if all(old[mid][k]==row[k] for k in ('category_id','phase','pitch_id'))]
            if len(hits)==1:
                mapped[number]=hits[0];unused.remove(hits[0])
            elif len(hits)>1:
                raise ValueError(f'Match identity ambiguous at Excel row {number}: {hits}')
    fixtures={};diff=[];updates=[];additions=[]
    for number,row,(day,start),home,away in pending:
        mid=mapped.get(number)
        if not mid:
            assert row['phase']=='group'
            mid='grupo-'+row['category_id']+'-'+row['group_name'].lower()+'-'+ '--'.join(sorted((row['home_team_id'],row['away_team_id'])))
            additions.append(mid)
        row['id']=mid
        change=[k for k in STRUCTURE if mid not in old or old[mid][k]!=row[k]]
        if change:
            if mid in old: updates.append(mid)
            diff.append(dict(accion='Modificado' if mid in old else 'Nuevo',numero_excel=number,id=mid,campos=change,
                             anterior={k:old[mid][k] for k in change} if mid in old else None,
                             nuevo={k:row[k] for k in change},partido=[home,away]))
        f11=row['category_id'] in ('infantil','cadete')
        duration=max(50 if f11 else 45,(43 if f11 else 39)+(0 if row['phase']=='group' else 12 if row['phase']=='final' else 8))
        tokens=(home,away) if row['phase']=='group' else tuple(compact(row[k]) for k in ('home_source','away_source'))
        fixtures[mid]=(row,number,day,start,duration,*tokens)
    for mid in sorted(unused):
        diff.append(dict(accion='Suprimido',id=mid,anterior={k:old[mid][k] for k in STRUCTURE}))
    return teams,groups,fixtures,diff


def previous_audit(baseline):
    teams={t['id']:t for t in baseline['teams']}
    groups={}
    for team in teams.values():
        groups.setdefault((team['category_id'],team['group_name']),[]).append(team['id'])
    fixtures={}
    for number,row in enumerate(baseline['matches'],1):
        when=datetime.fromisoformat(row['kickoff_at']).astimezone(TZ)
        phase=row['phase']
        f11=row['category_id'] in ('infantil','cadete')
        duration=max(50 if f11 else 45,(43 if f11 else 39)+
                     (0 if phase=='group' else 12 if phase=='final' else 8))
        sources=tuple(compact(row[k]) for k in ('home_source','away_source')) if phase!='group' else ('','')
        fixtures[row['id']]=({**row,'kickoff_at':when.isoformat()},number,when.day,when.hour*60+when.minute,duration,*sources)
    return audit(teams,groups,fixtures),fixtures


def issue_index(report,fixtures):
    ids={row[1]:mid for mid,row in fixtures.items()}
    return {(r['codigo'],tuple(sorted(ids[n] for n in r['filas'])),r['detalle']):r for r in report['incidencias']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('excel',type=Path);parser.add_argument('baseline',type=Path)
    args=parser.parse_args()
    w=load_workbook(args.excel,read_only=True)
    baseline=json.loads(args.baseline.read_text())
    teams,groups,fixtures,diff=assemble(w,baseline)
    dump=lambda name,value:(ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    dump('inventario.json',{'equipos':list(teams.values()),'partidos':[f[0] for f in fixtures.values()],
                           'sha256_excel':hashlib.sha256(args.excel.read_bytes()).hexdigest()})
    dump('diferencias.json',{'comparacion':diff,'hoja_cambios':list(w['Cambios'].values),
                             'totales':dict(Counter(row['accion'] for row in diff))})
    report=audit(teams,groups,fixtures)
    prior,prior_fixtures=previous_audit(baseline)
    old_index=issue_index(prior,prior_fixtures)
    new_index=issue_index(report,fixtures)
    report['incidencias_previas_por_tipo']=prior['incidencias_por_tipo']
    report['incidencias_nuevas_o_alteradas']=[dict(new_index[key],ids=key[1]) for key in sorted(new_index.keys()-old_index.keys())]
    report['incidencias_confirmadas_mas_de_tres']=[
        {'equipo':teams[t]['name'],'categoria':c,'fecha':day,'partidos':n}
        for (c,t,day),n in sorted(Counter(
            (row['category_id'],row[key],row['kickoff_at'][:10])
            for row,*_ in fixtures.values() if row['phase']=='group'
            for key in ('home_team_id','away_team_id')).items()) if n>3]
    dump('auditoria.json',report)
    print(Counter(row['accion'] for row in diff),report['incidencias_por_tipo'])


if __name__=='__main__':
    main()
