"""Apply the authorized no-show decision only to assigned consolation fixtures."""
import time
from urllib.request import build_opener

from acceso_individual_https import BASE, NoRedirect, credential, http, login, require

FEED = '/api/publico'
COMPETITION = '/api/planificador/competition'
RPC = '/sandbox/rest/v1/rpc/adjudicate_match'
CATEGORIES = {'u11', 'u12', 'infantil', 'cadete'}


def inspect(state):
    ids = {row['id'] for row in state['teams']
           if row['name'] == 'Sherdor FC Academy' and row['category_id'] in CATEGORIES}
    require(len(ids) == 4, 'Inventario Sherdor distinto del esperado.')
    fixtures = [m for m in state['matches']
                if m['phase'] == 'consolation' and m['category_id'] in CATEGORIES]
    pending = [m['id'] for m in fixtures if not m['home_team_id'] or not m['away_team_id']]
    targets = {m['id']: (m, 'home' if m['home_team_id'] in ids else 'away')
               for m in fixtures if m['home_team_id'] and m['away_team_id']
               and (m['home_team_id'] in ids or m['away_team_id'] in ids)}
    return targets, pending


def confirmed(m, loser):
    return m['status'] == 'finished' and (m['home_score'], m['away_score']) == (
        (0, 3) if loser == 'home' else (3, 0))


def apply(client, candidates):
    headers, role = login(client, credential('TROFEU_PREMIOS_ADMIN_CODE'))
    require(role in ('admin', 'superadmin'), 'La sesión debe pertenecer a Dirección.')
    try:
        private = http(client, BASE, COMPETITION, headers=headers, stage='Consultar Dirección')
        rows = {m['id']: m for m in private['matches']}
        for mid, (public, side) in candidates.items():
            row = rows[mid]
            for field in ('category_id', 'phase', 'home_team_id', 'away_team_id'):
                require(public[field] == row[field], 'Cruce público y privado divergentes: '+mid)
            if confirmed(row, side):
                continue
            require(row['status'] == 'scheduled' and row['home_score'] is None
                    and row['away_score'] is None, 'El partido ya tiene actividad: '+mid)
            events = http(client, BASE, '/sandbox/rest/v1/match_events?match_id=eq.'+mid,
                          headers=headers, stage='Confirmar acta sin eventos')
            require(not events, 'El acta contiene eventos: '+mid)
            result = http(client, BASE, RPC, headers=headers, value={
                'p_match_id': mid, 'p_updated_at': row['updated_at'], 'cause': 'incomparecencia',
                'loser': side, 'reference': 'Resolución oficial de Dirección del 29/12/2026 · incomparecencia Sherdor FC Academy en consolación',
            }, stage='Resolución administrativa '+mid)
            require(confirmed(result, side), 'Respuesta inesperada al resolver '+mid)
            print('::notice::Resolución aplicada a '+mid, flush=True)
    finally:
        http(client, BASE, '/sandbox/auth/v1/logout', headers=headers, value={}, status=204,
             stage='Cerrar sesión de Dirección')


def main():
    client = build_opener(NoRedirect())
    logged = set()
    started = time.monotonic()
    previous_pending = None
    while time.monotonic() - started < 220 * 60:
        state = http(client, BASE, FEED, stage='Marcador público')
        targets, pending = inspect(state)
        for mid, (m, side) in targets.items():
            if mid not in logged and confirmed(m, side):
                print(f"::notice::{mid} {m['category_id']}: {m['home_score']}–{m['away_score']} finalizado en HTTPS", flush=True)
                logged.add(mid)
        if pending != previous_pending:
            print('::notice::Cruces aún sin confirmar: '+(', '.join(pending) or 'ninguno'), flush=True)
            previous_pending = pending
        candidates = {mid: item for mid, item in targets.items() if not confirmed(*item)}
        if candidates:
            apply(client, candidates)
            time.sleep(8)
        elif not pending:
            return
        else:
            time.sleep(35)
    raise SystemExit('Quedaron cruces sin confirmar al cerrar el seguimiento.')


if __name__ == '__main__':
    main()
