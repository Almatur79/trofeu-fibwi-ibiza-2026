"""Generate an inert calendar mapping against the disposable reference schema."""
import json

import psycopg

from simular import DSN
from validar import CATEGORIES, FIELDS, ROOT, SITE_BY_PITCH, load


def main():
    teams,_,fixtures = load()
    with psycopg.connect(DSN) as db:
        with db.transaction():
            db.execute('set transaction read only')
            catalog = dict(((cat,name),tid) for cat,name,tid in
                           db.execute('select category_id,name,id from public.teams'))
            configured = dict(db.execute('select id,name from public.pitches'))
            categories = dict(db.execute('select id,name from public.categories'))
            reference = {}
            for mid,cat,home,away in db.execute("""select id,category_id,home_team_id,away_team_id
                    from public.matches where phase='group'"""):
                reference.setdefault((cat,frozenset((home,away))),[]).append(mid)
    team_mapping = {tid:catalog.get((row['category_id'],row['name'])) for tid,row in teams.items()}
    terms = []
    for row,line,_,_,_,home,away in fixtures.values():
        local,visitor = (team_mapping.get(row[key]) for key in ('home_team_id','away_team_id'))
        candidates = reference.get((row['category_id'],frozenset((local,visitor))),[]) if local and visitor else []
        terms.append(dict(**row,fila=line,local_fuente=home,visitante_fuente=away,
                          ids_historicos_candidatos=candidates))
    assert len(terms)==140 and len(teams)==51 and len(categories)==6
    payload = dict(
        autorizado_para_importar=False,
        categorias={code:dict(id=id,name=categories[id]) for code,id in CATEGORIES.items()},
        equipos=[dict(**row,id_existente_nombre_exacto=team_mapping[tid]) for tid,row in teams.items()],
        campos=[dict(etiqueta=label,id_ensayo=pitch,venue_id_ensayo=SITE_BY_PITCH[pitch],
                     nombre_en_catalogo=configured.get(pitch)) for label,pitch in FIELDS.values()],
        partidos=terms,
    )
    out = ROOT/'integracion.json'
    out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(partidos=len(terms),equipos=len(teams),
          equipos_nombre_exacto=sum(v is not None for v in team_mapping.values()),
          campos_id_en_catalogo=sum(p in configured for _,p in FIELDS.values()),
          cruces_grupo_con_id_historico_unico=sum(len(x['ids_historicos_candidatos'])==1 for x in terms)),
          ensure_ascii=False))


if __name__=='__main__':
    main()
