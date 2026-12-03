"""Check actual OR-Tools output against the independent calendar oracle."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import oraculo as ref
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modelo import solve_weather

book=ref.CANDIDATE['partidos']
mid=min((i for i,r in book.items() if r[2]=='rafel'),key=lambda i:book[i][0])
t,_,site,_=book[mid]
results=[]
for name,closure in [('parcial',{'site':site,'start':t,'end':t+1}),
                     ('jornada completa',{'site':site,'start':t//1440*1440,'end':(t//1440+1)*1440})]:
    request={'book':deepcopy(book),'locks':[],'closures':[closure]}
    before=deepcopy(request)
    try:
        proposal=solve_weather(request)
    except ValueError as exc:
        assert request==before
        results.append({'escenario':name,'estado':'sin propuesta guardable','detalle':str(exc)})
        continue
    alternative=proposal['book']
    errors=ref.schedule_errors(alternative)
    assert not errors, (name,errors)
    for i,(start,_,venue,_) in alternative.items():
        end=start+ref.fixture_rules(ref.FIXTURES[i])[0]+5
        assert venue!=site or end<=closure['start'] or start>=closure['end'],i
    results.append({'escenario':name,'estado':'validado independientemente','partidos_comprobados':len(alternative),
                    'partidos_movidos':sum(alternative[i]!=book[i] for i in book)})
assert results[0]['estado']=='validado independientemente',results
request={'book':deepcopy(book),'locks':[mid],'closures':[{'site':site,'start':t,'end':t+1}]}
before=deepcopy(request)
try:
    solve_weather(request)
except ValueError as exc:
    assert 'bloqueado' in str(exc) and request==before
    results.append({'escenario':'partido bloqueado','estado':'rechazado sin cambio'})
else:
    raise AssertionError('No se puede mover un partido bloqueado')
print(json.dumps(results,ensure_ascii=False,indent=2))
