"""Condición necesaria de Infantil B que imposibilita el cupo de tres."""
from ortools.sat.python import cp_model
from optimizar import sporting_data

def main():
    _,matches,teams,groups,paths,_,_=sporting_data()
    members=groups['infantil','B']
    assert len(members)==6
    fixtures=[(i,m) for i,m in matches.items() if m['phase']=='group' and m['category_id']=='infantil' and m['group_name']=='B']
    assert len(fixtures)==15
    for team in members:
        assert max(len(ids) for t,_,_,ids in paths if t==team)==7
        assert sum(team in (m['home_team_id'],m['away_team_id']) for _,m in fixtures)==5
    # Incluso sin margen ni espera, dos partidos simultáneos de F11
    # requieren campos distintos. El grupo B dispone de una sola sede.
    model=cp_model.CpModel()
    played={i:model.NewBoolVar(i) for i,_ in fixtures}
    model.Add(43*sum(played.values())<=120)
    for team in members:
        # Hasta seis partidos entre las jornadas del 28 y 29.
        model.Add(sum(played[i] for i,m in fixtures if team in (m['home_team_id'],m['away_team_id']))>=1)
    solver=cp_model.CpSolver()
    status=solver.Solve(model)
    print(solver.StatusName(status))
    assert status==cp_model.INFEASIBLE
    for team in members:
        print(teams[team]['name'], '5 partidos de grupo; 7 si juega semifinal y final o tercer puesto')

if __name__=='__main__':
    main()
