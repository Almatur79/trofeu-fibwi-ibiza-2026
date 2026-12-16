"""Reproduce the exact preproduction fingerprint and rehearse SQL apply/rollback locally."""
import json
from pathlib import Path
import psycopg
from psycopg import sql

ROOT=Path(__file__).resolve().parent
DSN='postgresql://postgres@127.0.0.1:55439/trofeu_cert_calendario_oficial_local'


def insert(db,table,rows):
    for row in rows:
        keys=list(row)
        db.execute(sql.SQL('INSERT INTO public.{} ({}) VALUES ({})').format(sql.Identifier(table),
                   sql.SQL(',').join(map(sql.Identifier,keys)),sql.SQL(',').join([sql.Placeholder() for _ in keys])),list(row.values()))


def reject(db,script,message):
    try:
        db.execute(script)
    except psycopg.errors.RaiseException as error:
        db.execute('rollback')
        assert message in str(error)
        return
    raise AssertionError('La operación debía abortar')


def main():
    before=json.loads((ROOT/'referencia-140.json').read_text())
    target=json.loads((ROOT/'inventario.json').read_text())
    with psycopg.connect(DSN,autocommit=True) as db:
        with db.transaction():
            assert db.execute('select count(*) from public.matches where kickoff_at is not null').fetchone()==(0,)
            db.execute("insert into public.pitches(id,venue_id,name,formats) values ('kiko1','kiko','Kiko Serra 1','{7,8}'),('kiko2','kiko','Kiko Serra 2','{7,8}')")
            db.execute('delete from public.matches')
            db.execute('delete from public.teams')
            insert(db,'teams',before['teams'])
            insert(db,'matches',before['matches'])
        baseline=db.execute('select * from public.matches order by id').fetchall()
        before_teams=db.execute('select * from public.teams order by id').fetchall()
        apply=(ROOT/'aplicar-145.sql').read_text()
        reverse=(ROOT/'revertir-145.sql').read_text()
        reject(db,apply,'Proyecto de preproducción incorrecto')
        db.execute("update trofeu_private.preprod_identity set project_ref='xlazediodcplxnkusakb'")
        db.execute(apply)
        from datetime import datetime
        cols=('id','category_id','phase','group_name','kickoff_at','pitch_id','home_team_id','away_team_id','home_source','away_source')
        expected={tuple(datetime.fromisoformat(r[c]) if c=='kickoff_at' else r[c] for c in cols) for r in target['partidos']}
        assert set(db.execute('select '+','.join(cols)+' from public.matches').fetchall())==expected
        test_id=target['partidos'][0]['id']
        venue=db.execute('select venue from public.matches where id=%s',(test_id,)).fetchone()[0]
        db.execute("update public.matches set venue='Cambio de ensayo' where id=%s",(test_id,))
        reject(db,reverse,'El calendario posterior cambió')
        db.execute('update public.matches set venue=%s where id=%s',(venue,test_id))
        db.execute(reverse)
        assert db.execute('select * from public.matches order by id').fetchall()==baseline
        assert db.execute('select * from public.teams order by id').fetchall()==before_teams
        print('Migración local: 145 filas cotejadas; reversión exacta de 140 partidos y 51 equipos. Guardas de proyecto y cambio posterior verificadas.')


if __name__=='__main__':
    main()
