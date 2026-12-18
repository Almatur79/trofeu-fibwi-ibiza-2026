"""Private opponent-player awards, independent of scores and sporting standings."""
from uuid import UUID

import psycopg

CATEGORIES=('u9','u10','u11','u12','infantil','cadete')


class AwardError(ValueError):
    def __init__(self,status,message):
        super().__init__(message)
        self.status=status


def fixture(db,match_id):
    return db.execute("""select id,category_id,home_team_id,away_team_id,status,pitch_id,venue,kickoff_at
        from public.matches where id=?""",(match_id,)).fetchone()


def ballot(db,match):
    if match['status']!='finished' or not match['home_team_id'] or not match['away_team_id']:
        return {'enabled':False}
    sides=(match['home_team_id'],match['away_team_id'])
    players=list(db.execute("""select p.id::text,p.team_id,p.shirt_number,p.full_name
        from public.players p join public.teams t on t.id=p.team_id
        where p.team_id in (?,?) and t.category_id=? order by p.shirt_number,p.full_name,p.id""",
        (*sides,match['category_id'])))
    votes={r['voter_team_id']:r['player_id'] for r in db.execute(
        'select voter_team_id,player_id::text from trofeu_awards.valid_votes where match_id=?',(match['id'],))}
    return {'enabled':True,'sides':sides,'players':players,'votes':votes}


def player_id(value):
    if not isinstance(value,str):
        raise AwardError(422,'Jugador inválido.')
    try:
        return str(UUID(value))
    except ValueError as exc:
        raise AwardError(422,'Jugador inválido.') from exc


def lock_awards(db):
    db.execute('select pg_advisory_xact_lock(20261229, 1)')


def save_ballot(db,match,user,body):
    votes=body.get('votes')
    if not isinstance(votes,dict) or not 1<=len(votes)<=2:
        raise AwardError(422,'Selecciona uno o dos jugadores.')
    current=ballot(db,match)
    if not current['enabled']:
        raise AwardError(422,'La votación se abre al finalizar el partido.')
    sides=current['sides']
    candidate={p['id']:p['team_id'] for p in current['players']}
    parsed={}
    for side,raw in votes.items():
        pid=player_id(raw)
        if side not in sides or candidate.get(pid)!=sides[1-sides.index(side)]:
            raise AwardError(422,'Elige un jugador del equipo rival.')
        parsed[side]=pid
    lock_awards(db)
    try:
        for side,pid in parsed.items():
            db.execute("""insert into trofeu_awards.votes(match_id,voter_team_id,player_id,actor)
                values (?,?,?,?) on conflict(match_id,voter_team_id) do update
                set player_id=excluded.player_id,actor=excluded.actor
                where votes.player_id is distinct from excluded.player_id""",(match['id'],side,pid,user))
    except psycopg.errors.CheckViolation as exc:
        raise AwardError(409,'El partido o la plantilla cambió. Vuelve a consultar.') from exc
    return ballot(db,match)


def rankings(db):
    rows=db.execute("""with appearances as (
          select team_id,count(*) played from (
            select home_team_id team_id from public.matches where status='finished'
            union all select away_team_id from public.matches where status='finished'
          ) teams group by team_id
        ), totals as (
          select category_id,player_id::text,shirt_number,full_name,team_id,team_name,count(*) votes
          from trofeu_awards.valid_votes group by category_id,player_id,shirt_number,full_name,team_id,team_name
        )
        select totals.*,coalesce(played,0) played,rank() over(partition by category_id order by votes desc) position
        from totals left join appearances using(team_id)
        order by category_id,votes desc,full_name,player_id""")
    entries={category:[] for category in CATEGORIES}
    for row in rows:
        entries[row['category_id']].append(row)
    return entries


def overview(db):
    tables=rankings(db)
    confirmed={}
    for row in db.execute('select category_id,player_id::text,votes from trofeu_awards.winners'):
        match=next((entry for entry in tables[row['category_id']] if entry['player_id']==row['player_id']
                    and entry['position']==1 and entry['votes']==row['votes']),None)
        confirmed[row['category_id']]=match or {'stale':True}
    matches=list(db.execute("""select m.id,m.category_id,m.kickoff_at,m.pitch_id,m.venue,m.home_team_id,m.away_team_id,
           h.name home,a.name away,count(v.id) votes from public.matches m
           join public.teams h on h.id=m.home_team_id join public.teams a on a.id=m.away_team_id
           left join trofeu_awards.valid_votes v on v.match_id=m.id
           where m.status='finished' group by m.id,h.name,a.name
           order by m.kickoff_at,m.id"""))
    for row in matches:
        if row['kickoff_at']:
            row['kickoff_at']=row['kickoff_at'].isoformat()
    return {'rankings':tables,'confirmed':confirmed,'matches':matches}


def confirm_winner(db,user,body):
    category=body.get('category')
    pid=player_id(body.get('player'))
    if category not in CATEGORIES:
        raise AwardError(422,'Categoría inválida.')
    lock_awards(db)
    leader=next((row for row in rankings(db)[category] if row['player_id']==pid and row['position']==1),None)
    if not leader:
        raise AwardError(422,'Selecciona a un jugador empatado en primera posición o al líder.')
    db.execute("""insert into trofeu_awards.winners(category_id,player_id,votes,actor)
        values (?,?,?,?) on conflict(category_id) do update set player_id=excluded.player_id,
        votes=excluded.votes,actor=excluded.actor,confirmed_at=clock_timestamp()""",(category,pid,leader['votes'],user))
    return leader
