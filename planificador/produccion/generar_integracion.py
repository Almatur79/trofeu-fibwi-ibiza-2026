"""Generate the private workspace schema and seed without publishing the calendar."""
import json
from generar import HERE, grounds, insert, rest_rows
from servidor import INITIAL, SCHEMA

schema=SCHEMA.replace("text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                      "text not null default (to_char(now() at time zone 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"'))")
schema=schema.replace('create table if not exists ', 'create table trofeu_private.').strip()
seed=insert('trofeu_private.workspace',[{'id':1,'revision':0,'draft':json.dumps(INITIAL)}])
seed+=insert('trofeu_private.catalog',[
    {'kind':kind,'id':row['id'],'payload':json.dumps(row,ensure_ascii=False)}
    for kind in ('categories','teams','venues','pitches','matches') for row in rest_rows(kind,None)])
catalog=json.loads((HERE/'catalogo-alojado.json').read_text())
seed+=grounds(catalog)
print((HERE/'integrar.sql.in').read_text().replace('-- PRIVATE_SCHEMA', schema).replace('-- SEED',seed),end='')
