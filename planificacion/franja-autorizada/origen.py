"""Adscripciones publicadas y catálogo deportivo para las citaciones."""
from optimizar import LOCAL

MALLORCA={'cad-02','cad-07','inf-02','inf-06','inf-07','u11-02','u11-03','u11-07','u9-01'}
OTHER={
 'cad-01':'Reino Unido','cad-03':'Uzbekistán','cad-06':'Uzbekistán',
 'inf-01':'Portugal','inf-03':'Uzbekistán','inf-08':'Uzbekistán','u10-01':'Portugal',
 'u11-01':'Barcelona','u11-08':'Madrid','u12-01':'Alicante','u12-02':'Alemania',
 'u12-05':'Gran Canaria','u12-06':'Uzbekistán','u9-05':'Alemania',
}

def origin(team,category):
    if team in MALLORCA:
        return 'Mallorca'
    if team in OTHER:
        return OTHER[team]
    assert int(team[-2:]) in LOCAL[category]
    return 'Ibiza'
