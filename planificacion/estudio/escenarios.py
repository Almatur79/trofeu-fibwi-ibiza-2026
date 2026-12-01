"""Escenarios de estudio, independientes de la aplicación y Supabase."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Scenario:
    cad: bool=False
    a11: bool=False
    travel: bool=False
    morning: int=0
    afternoon: int=0
    genova: bool=True

SCENARIOS={
    'A':Scenario(cad=True),
    'B':Scenario(a11=True),
    'C':Scenario(cad=True,a11=True),
    'D':Scenario(travel=True),
    'E':Scenario(morning=30),
    'F':Scenario(afternoon=60),
    'H':Scenario(genova=False),
    'BASE':Scenario(),
}

BASE_WINDOWS=[(0,900,1020),(1,540,810),(1,930,1140),(2,540,810),(2,930,1080)]
def windows(sc):
    return [*BASE_WINDOWS[:3],(2,540,810+sc.morning),(2,930,1080+sc.afternoon)]

# Estimaciones conservadoras en minutos, sin tráfico en directo. A esto se añaden
# 15 minutos de citación.
ROADS={
    ('putxet','josep'):25, ('putxet','rafel'):20, ('putxet','canto'):15,
    ('putxet','antoni'):30, ('putxet','kiko'):20,
    ('josep','rafel'):25, ('josep','canto'):25, ('josep','antoni'):25, ('josep','kiko'):20,
    ('rafel','canto'):20, ('rafel','antoni'):20, ('rafel','kiko'):25,
    ('canto','antoni'):30, ('canto','kiko'):20, ('antoni','kiko'):30,
}
def travel_time(a,b):
    if a==b:
        return 0
    return 15+(ROADS.get((a,b)) or ROADS[b,a])
