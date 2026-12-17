"""Run three complete tournament simulations with the exact staged Excel fixtures."""
import json
from pathlib import Path
import sys
import psycopg
from psycopg.rows import dict_row

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'calendario-oficial'))
from simular import exercise
from preparar import compact
from datetime import datetime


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
        for branch in 'ABC':
            result=exercise(db,branch,teams,groups,fixtures,audit['sub11'][branch],independent=True)
            db.rollback()
            assert initial==db.execute('select * from public.matches order by id').fetchall()
            db.rollback()
            print(json.dumps({**result,'reversion_verificada':True},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
