"""Adapter between the planner's validated state and the hosted competition tables."""
from uuid import UUID, uuid5

from modelo import rest_rows

NAMESPACE = UUID('2eaa151a-835a-4da5-8cee-47ce4cab3640')
SITES = {'putxet','josep','rafel'}


def hosted_pitch(key):
    site, mode = key.split('-')
    if site=='canto' or (site in SITES and mode=='0'):
        return key
    return site if mode=='0' else site+mode


PITCHES = {hosted_pitch(p['id']):p['id'] for p in rest_rows('pitches',None)}


def mapped_id(kind,key):
    return str(uuid5(NAMESPACE,kind+':'+key))


def add_revisions(db,rows):
    for record in db.execute('select id,updated_at from public.matches'):
        if record['id'] in rows:
            rows[record['id']]['updated_at']=record['updated_at'].isoformat()
    return rows


def store_schedule(db,book):
    if {r['id'] for r in db.execute('select id from public.matches')}!=book.keys():
        raise ValueError('Cambió el inventario de partidos.')
    for row in rest_rows('matches',book):
        changed=db.execute("""update public.matches set kickoff_at=?, pitch_id=?, venue=?,
            updated_at=clock_timestamp() where id=? and (kickoff_at,pitch_id,venue)
            is distinct from (?::timestamptz,?,?)""",
            (row['kickoff_at'],hosted_pitch(row['pitch_id']),row['venue'],row['id'],
             row['kickoff_at'],hosted_pitch(row['pitch_id']),row['venue']))
        if changed.rowcount not in (0,1):
            raise RuntimeError('No se pudo publicar el partido.')


def store_results(db,rows,mid):
    m=rows[mid]
    db.execute("""update public.matches set status=?,scoring_mode=?,home_score=?,away_score=?,
      home_fair_play=?,away_fair_play=?,home_penalties=?,away_penalties=?,updated_at=?
      where id=?""",(m['status'],m['scoring_mode'],m['home_score'],m['away_score'],
      m.get('home_fair_play') or 0,m.get('away_fair_play') or 0,m['home_penalties'],m['away_penalties'],
      m['updated_at'],mid))
    store_bracket(db,rows)


def store_bracket(db,rows):
    for mid,m in rows.items():
        if m['phase']!='group' and m['status']=='scheduled':
            db.execute("""update public.matches set home_team_id=?,away_team_id=?,
               updated_at=clock_timestamp() where id=? and status='scheduled'
               and (home_team_id,away_team_id) is distinct from (?,?)""",
               (m['home_team_id'],m['away_team_id'],mid,m['home_team_id'],m['away_team_id']))


def store_player(db,player):
    row=db.execute("""insert into public.players(id,team_id,full_name,shirt_number)
        values (?,?,?,?) on conflict(team_id,shirt_number) do update set full_name=excluded.full_name
        returning id""",
        (mapped_id('player',player['id']),player['team_id'],player['full_name'],player['shirt_number'])).fetchone()
    player['public_id']=str(row['id'])


def store_event(db,item):
    player_id=None
    if item['player_id']:
        row=db.execute("select payload::jsonb->>'public_id' as public_id from players where id=?",
                       (item['player_id'],)).fetchone()
        player_id=(row and row['public_id']) or mapped_id('player',item['player_id'])
    key=mapped_id('event',item['id'])
    if item['cancelled_at']:
        db.execute('update public.match_events set cancelled_at=?,cancelled_by=? where id=?',
                   (item['cancelled_at'],item['cancelled_by'],key))
    else:
        db.execute("""insert into public.match_events(id,match_id,team_id,player_id,event_type,minute,
            request_id,created_by,created_at) values (?,?,?,?,?,?,?,?,?)""",
            (key,item['match_id'],item['team_id'],player_id,item['event_type'],item['minute'],
             key,item['actor'],item['created_at']))


def clear_group(db,category,group):
    db.execute('delete from public.group_qualifications where category_id=? and group_name=?',(category,group))


def store_group(db,category,group,teams,actor):
    clear_group(db,category,group)
    for position,team in enumerate(teams,1):
        db.execute("""insert into public.group_qualifications(category_id,group_name,position,team_id,confirmed_by)
                   values (?,?,?,?,?)""",(category,group,position,team,actor))
