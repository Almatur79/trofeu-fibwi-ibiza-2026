"""Run three complete tournament simulations with the exact staged Excel fixtures."""
import json
import os
import random
from collections import Counter
from uuid import UUID
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
import psycopg
from psycopg.rows import dict_row
from psycopg import sql

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'calendario-oficial'))
from simular import exercise
from preparar import compact
from datetime import datetime


def rehearse_awards(db):
    import premios
    from servidor import PostgresSession
    actor = str(UUID(int=999))
    db.execute('insert into auth.users(id) values (%s)',(actor,))
    db.execute("insert into public.user_roles(user_id,role) values (%s,'admin')",(actor,))
    db.execute("""insert into public.players(team_id,full_name,shirt_number)
                  select id,'Jugador de ensayo',9 from public.teams""")
    players = {r['team_id']:str(r['id']) for r in db.execute('select id,team_id from public.players')}
    db.execute('set local role trofeu_worker')
    session = PostgresSession(db)
    fixtures = list(db.execute('select id from public.matches order by id'))
    for row in fixtures:
        match = premios.fixture(session,row['id'])
        home,away = match['home_team_id'],match['away_team_id']
        votes = {'votes':{home:players[away],away:players[home]}}
        assert premios.save_ballot(session,match,actor,votes)['votes']==votes['votes']
        if row==fixtures[0]:
            assert premios.save_ballot(session,match,actor,votes)['votes']==votes['votes']
    report = premios.overview(session)
    assert len(report['matches'])==len(fixtures)==145
    assert all(row['votes']==2 for row in report['matches'])
    for category,ranking in report['rankings'].items():
        assert ranking and ranking[0]['position']==1
        assert all(row['votes']==row['played'] for row in ranking)
        premios.confirm_winner(session,actor,{'category':category,'player':ranking[0]['player_id']})
    assert len(premios.overview(session)['confirmed'])==6
    db.execute('reset role')
    return {'votos_ensayo':290,'ganadores_ensayo':6,'reenvio_sin_duplicar':True}


def check_restore(db):
    source='trofeu_cert_calendario_oficial_local'
    destination='trofeu_cert_copia_premios_local'
    restore_env={**os.environ,'PGHOST':'127.0.0.1','PGPORT':'55439','PGUSER':'postgres'}
    db.commit()  # The backup reader must see committed fixture votes and winners.
    with TemporaryDirectory() as directory:
        archive=str(Path(directory)/'restore.dump')
        subprocess.run(['pg_dump','-Fc','-f',archive,source],env=restore_env,check=True)
        subprocess.run(['createdb',destination],env=restore_env,check=True)
        subprocess.run(['pg_restore','--exit-on-error','-d',destination,archive],env=restore_env,check=True)
        with psycopg.connect('postgresql://postgres@127.0.0.1:55439/'+destination,row_factory=dict_row) as restored:
            tables=db.execute("""select schemaname,tablename from pg_tables
                where schemaname in ('public','trofeu_private','trofeu_awards','auth') order by 1,2""").fetchall()
            counts={}
            for table in tables:
                name=table['schemaname']+'.'+table['tablename']
                query=sql.SQL("select count(*) n, md5(string_agg(to_jsonb(t)::text,'|' order by to_jsonb(t)::text)) h from {} t").format(
                    sql.Identifier(table['schemaname'],table['tablename']))
                before=db.execute(query).fetchone()
                assert restored.execute(query).fetchone()==before,name
                counts[name]=before['n']
            assert counts['trofeu_awards.votes']==290 and counts['trofeu_awards.winners']==6
            assert counts['public.matches']==145 and counts['public.teams']==53
            print(json.dumps({'restauracion_desde_pg_dump':True,'tablas_cotejadas':len(counts),
                'partidos':counts['public.matches'],'equipos':counts['public.teams'],
                'votos':counts['trofeu_awards.votes'],'ganadores':counts['trofeu_awards.winners']},ensure_ascii=False),flush=True)


def main():
    data=json.loads((ROOT/'inventario.json').read_text())
    audit=json.loads((ROOT/'auditoria.json').read_text())
    teams={t['id']:t for t in data['equipos']}
    groups={}
    for team in teams.values():
        groups.setdefault((team['category_id'],team['group_name']),[]).append(team['id'])
    fixtures={}
    for number,row in enumerate(data['partidos'],1):
        when=datetime.fromisoformat(row['kickoff_at'])
        tokens=tuple(compact(row[k]) for k in ('home_source','away_source')) if row['phase']!='group' else ('','')
        fixtures[row['id']]=(row,number,when.day,when.hour*60+when.minute,0,*tokens)
    with psycopg.connect('postgresql://postgres@127.0.0.1:55439/trofeu_cert_calendario_oficial_local',row_factory=dict_row,
                         options='-c search_path=trofeu_private,pg_catalog') as db:
        initial=db.execute('select * from public.matches order by id').fetchall()
        assert len(initial)==146 and all(row['kickoff_at'] is None for row in initial)
        db.rollback()
        runs=int(os.environ.get('TROFEU_CERT_MASIVA','0'))
        if runs:
            histogram=Counter()
            for index in range(runs):
                branch='ABC'[index%3]
                rng=random.Random(20261227+index)
                order={key:rng.sample(value,len(value)) for key,value in groups.items()}
                result=exercise(db,branch,teams,order,fixtures,audit['sub11'][branch],
                                independent=True,rng=rng,reverse=index%2==0)
                db.rollback()
                histogram[branch]+=1
                if (index+1)%25==0 or index+1==runs:
                    assert initial==db.execute('select * from public.matches order by id').fetchall()
                    db.rollback()
                    print(json.dumps({'torneos':index+1,'partidos':145*(index+1),
                        'clasificaciones':result['clasificaciones']*(index+1),
                        'ramas':dict(histogram),'rollback_verificado':True}),flush=True)
            return
        for branch in 'ABC':
            result=exercise(db,branch,teams,groups,fixtures,audit['sub11'][branch],independent=True)
            if os.environ.get('TROFEU_CERT_PREMIOS')=='1':
                result.update(rehearse_awards(db))
            if branch=='C' and os.environ.get('TROFEU_CERT_COPIA_PREMIOS')=='1':
                print(json.dumps(result,ensure_ascii=False),flush=True)
                check_restore(db)
                return
            db.rollback()
            if os.environ.get('TROFEU_CERT_PREMIOS')=='1':
                assert db.execute('select count(*) n from trofeu_awards.votes').fetchone()['n']==0
            assert initial==db.execute('select * from public.matches order by id').fetchall()
            db.rollback()
            print(json.dumps({**result,'reversion_verificada':True},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
