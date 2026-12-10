"""Verifies the actual Python-to-PostgreSQL route in a disposable local clone."""

from datetime import datetime, timezone
from pathlib import Path
import sys
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'planificador'))
import alojado
from servidor import PostgresSession


def main():
    with psycopg.connect(host='127.0.0.1',port=55432,user='postgres',dbname='postgres',row_factory=dict_row,
                         options='-c search_path=trofeu_private,pg_catalog') as conn:
        actor=uuid4()
        conn.execute('insert into auth.users values (%s)',(actor,))
        conn.execute("insert into public.user_roles(user_id,role) values (%s,'superadmin')",(actor,))
        conn.execute("select set_config('request.jwt.claim.sub',%s,true)",(str(actor),))
        match=conn.execute('select id,home_team_id,category_id from public.matches where home_team_id is not null order by id limit 1').fetchone()
        team,category=match['home_team_id'],match['category_id']
        players=Jsonb([{'team_id':team,'category_id':category,'full_name':'Ficticio Prueba','shirt_number':9}])
        conn.execute("select public.import_roster(%s,%s,%s,'[]')",(team,category,players))
        public_id=conn.execute('select id from public.players where team_id=%s and shirt_number=9',(team,)).fetchone()['id']
        conn.execute("update public.matches set status='live',scoring_mode='events' where id=%s",(match['id'],))
        alojado.store_event(PostgresSession(conn),{'id':str(uuid4()),'player_id':team+'-9','cancelled_at':None,
                          'match_id':match['id'],'team_id':team,'event_type':'goal','minute':5,'actor':str(actor),
                          'created_at':datetime.now(timezone.utc).isoformat()})
        assert conn.execute('select player_id from public.match_events where match_id=%s',(match['id'],)).fetchone()['player_id']==public_id
        conn.rollback()
    print('Acta integrada PostgreSQL: el gol referencia el UUID importado y todos los datos se revierten.')


if __name__=='__main__':
    main()
