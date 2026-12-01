"""Prueba de una condición necesaria relajada, a minutos exactos."""
from itertools import product

from ortools.sat.python import cp_model

from planificar import load

def certify(same_venue, transfer=17):
    model=cp_model.CpModel()
    windows=[(9*60,13*60+30),(15*60+30,18*60)]

    def match(name,length,afternoon_only=False):
        ranges=[(a,b-length) for a,b in windows[int(afternoon_only):]]
        start=model.NewIntVarFromDomain(cp_model.Domain.FromIntervals(ranges),name)
        block=model.NewFixedSizeIntervalVar(start,length,name)
        return start,block

    # Solo se retienen siete cruces Cadete, una semifinal y la final Alevín.
    cad=[match(f'Cadete {i+1}',43) for i in range(7)]
    semi=match('Semifinal Sub-11',39)
    final=match('Final Sub-11',39,True)
    model.Add(final[0]>=semi[0]+78)
    for (a,_),(b,_) in zip(cad,cad[1:]):
        model.Add(a+43<=b)
    if same_venue:
        group=match('Al menos un partido de grupo Sub-11',39)
        model.Add(group[0]+39<=semi[0])
        model.AddNoOverlap([block for _,block in (*cad,group,semi,final)])
    else:
        for (c,_),(a,_) in product(cad,(semi,final)):
            order=model.NewBoolVar('Orden')
            model.Add(a>=c+43+transfer).OnlyEnforceIf(order)
            model.Add(c>=a+39+transfer).OnlyEnforceIf(order.Not())
    solver=cp_model.CpSolver()
    return solver.StatusName(solver.Solve(model))

def main():
    _,matches,teams,groups=load()
    assert len(teams)==51 and len(matches)==146
    cad_a=[m for m in matches.values() if m['category_id']=='cadete' and m['phase']=='group' and m['group_name']=='A']
    assert len(cad_a)==10
    cad_cross=[m for m in matches.values() if m['category_id']=='cadete' and m['phase']!='group']
    assert len(cad_cross)==8
    for m in cad_cross:
        sources=[m[k+'_source'] for k in ('home','away')]
        assert any(s.endswith('A') or ':cadete-sf' in s for s in sources)
    assert 'cad-02' in groups['cadete','A'] and 'u11-02' in groups['u11','A']
    a11_group=[m for m in matches.values() if m['category_id']=='u11' and m['phase']=='group']
    assert len(a11_group)==30

    # Con duraciones reglamentarias, capacidad de Cadete A hasta las 15:30 del 28:
    assert 120//43+270//43==8
    earliest_end=15*60+30+2*43
    earliest_knockout=earliest_end+43
    assert earliest_knockout==17*60+39 and earliest_knockout+2*43>19*60
    # Sub-11 comparte un máximo de dos campos en una sola sede por jornada.
    assert 2*(120//39+270//39+210//39)==28
    for same in (True,False):
        status=certify(same)
        print(('MISMA SEDE' if same else 'SEDES DISTINTAS (17 min)'),status)
        assert status=='INFEASIBLE'

if __name__=='__main__':
    main()
