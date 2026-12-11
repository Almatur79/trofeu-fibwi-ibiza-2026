"""Reglas del acta de partido y sus rectificaciones."""
EVENT_TYPES = {'goal', 'own_goal', 'yellow_card', 'second_yellow', 'red_card'}
# second_yellow adds one point to the first yellow already recorded for the player.
FAIR_PLAY = {'yellow_card': 1, 'second_yellow': 1, 'red_card': 3}


def totals(match, events):
    teams = {match['home_team_id']: 'home', match['away_team_id']: 'away'}
    result = {key: 0 for key in ('home_score', 'away_score', 'home_fair_play', 'away_fair_play')}
    cautions = set()
    sent_off = set()
    for event in events:
        if event.get('cancelled_at'):
            continue
        player = event.get('player_id')
        kind = event['event_type']
        side = teams[event['team_id']]
        if player and player in sent_off:
            raise ValueError('El jugador ya está expulsado.')
        if kind == 'yellow_card' and player:
            if player in cautions:
                raise ValueError('Registra la doble amarilla para la segunda amonestación.')
            cautions.add(player)
        if kind == 'second_yellow' and (not player or player not in cautions):
            raise ValueError('La doble amarilla exige identificar a un jugador ya amonestado.')
        if kind in ('second_yellow', 'red_card') and player:
            sent_off.add(player)
        if kind == 'own_goal':
            side = 'away' if side == 'home' else 'home'
        if kind in ('goal', 'own_goal'):
            result[side+'_score'] += 1
        else:
            result[side+'_fair_play'] += FAIR_PLAY[kind]
    return result
