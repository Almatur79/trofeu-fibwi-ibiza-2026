"""Condiciones necesarias independientes. Menos partidos y restricciones que el modelo completo."""
from itertools import product
from ortools.sat.python import cp_model

def bound(morning,afternoon,small,big,same,route):
    model=cp_model.CpModel()
    windows=[(540,810+morning),(930,1080+afternoon)]
    cad_groups_early=120//big+270//big
    assert cad_groups_early<10
    last_group=930+(10-cad_groups_early)*big
    early_cad=max(0,(1140-last_group-big)//big)
    n_cad=8-early_cad
    left_small=max(0,30-2*(120//small+270//small+210//small))
    earlier_semis=not left_small
    assert not earlier_semis

    def game(name,length,pm=False):
        starts=model.NewIntVarFromDomain(cp_model.Domain.FromIntervals([(a,b-length) for a,b in windows[int(pm):]]),name)
        return starts,model.NewFixedSizeIntervalVar(starts,length,name)

    cad=[game(f'Cadete {i}',big) for i in range(n_cad)]
    semi=game('Una semifinal Sub-11',small)
    final=game('Final Sub-11',small,True)
    model.Add(final[0]>=semi[0]+2*small)
    for (a,_),(b,_) in zip(cad,cad[1:]):
        model.Add(a+big<=b)
    if same:
        group=[game(f'Turno de grupos Sub-11 {i}',small) for i in range((left_small+1)//2)]
        for t,_ in group:
            model.Add(t+small<=semi[0])
        model.AddNoOverlap([block for _,block in (*cad,*group,semi,final)])
    else:
        for (c,_),(a,_) in product(cad,(semi,final)):
            order=model.NewBoolVar('Orden')
            model.Add(a>=c+big+route).OnlyEnforceIf(order)
            model.Add(c>=a+small+route).OnlyEnforceIf(order.Not())
    solver=cp_model.CpSolver()
    return solver.StatusName(solver.Solve(model))

if __name__=='__main__':
    for name,m,a in [('BASE',0,0),('E',30,0),('F',0,60)]:
        for label,s,b in [('reglamentario',39,43),('compacto',42,44),('referencia',45,50)]:
            print(name,label,'misma sede:',bound(m,a,s,b,True,40),'sedes distintas:',bound(m,a,s,b,False,40))
