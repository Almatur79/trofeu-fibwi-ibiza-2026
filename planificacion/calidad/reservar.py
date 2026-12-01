"""Reserva hasta 12 minutos por eliminatoria sin mover horarios ni partidos."""
import argparse
import json
from itertools import product
from pathlib import Path

from comparar import read,verify
from optimizar import block,hours,sporting_data,Scenario,travel_time,F11

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('base',type=Path)
    parser.add_argument('salida',type=Path)
    parser.add_argument('--maximo',type=int,default=12)
    a=parser.parse_args()
    base=read(a.base)
    _,matches,_,_,_,possible,pairs=sporting_data()
    setup=dict(base['ajustes'])
    spans=hours(Scenario(**base['condiciones']),setup)
    book=base['partidos']
    slack={i:spans[w][2]-(t%1440) for i,(t,w,v,p) in book.items()}
    for i,(t,w,v,p) in book.items():
        for j,(u,x,z,q) in book.items():
            if t<u and v==z and (not p or not q or p==q):
                slack[i]=min(slack[i],u-t)
    for i,j in pairs:
        x,y=sorted((i,j),key=lambda k:book[k][0])
        t,w,v,p=book[x]
        u,z,q,r=book[y]
        needed=max(setup['turns'][int(matches[x]['category_id'] in F11)],travel_time(v,q))
        slack[x]=min(slack[x],u-t-needed)
    for i,j in product(*(sorted(i for i,v in possible.items() if t in v) for t in ('cad-02','u11-02'))):
        x,y=sorted((i,j),key=lambda k:book[k][0])
        t,_,v,_=book[x]
        u,_,z,_=book[y]
        slack[x]=min(slack[x],u-t-travel_time(v,z))
    for j,m in matches.items():
        for s in (m['home_source'],m['away_source']):
            if s and ':' not in s:
                for i,g in matches.items():
                    if g['phase']=='group' and g['category_id']==m['category_id'] and g['group_name']==s[-1]:
                        slack[i]=min(slack[i],book[j][0]-book[i][0])
    setup['reserve_by_match']={}
    for i,m in matches.items():
        if m['phase']=='group':
            continue
        allowance=slack[i]-(43 if m['category_id'] in F11 else 39)
        if allowance>0:
            setup['reserve_by_match'][i]=min(allowance,a.maximo)
    setup['mode']='reservas individuales verificadas'
    result=dict(base,ajustes=setup,estado='VERIFICADO')
    verify(result)
    a.salida.write_text(json.dumps(result,indent=2))
    print(a.salida, flush=True)

if __name__=='__main__':
    main()
