-- Ejecutar exclusivamente en preproducción. No modifica el calendario de forma persistente.
BEGIN;
DO $$
DECLARE m record; w text; l text;
BEGIN
 SELECT id,home_team_id,away_team_id INTO STRICT m FROM public.matches WHERE home_team_id IS NOT NULL AND away_team_id IS NOT NULL AND status='scheduled' ORDER BY id LIMIT 1;
 UPDATE public.matches SET phase='semifinal',status='finished',home_score=1,away_score=1,home_penalties=4,away_penalties=3 WHERE id=m.id;
 SELECT public.resolve_match_outcome(m.id,'W'),public.resolve_match_outcome(m.id,'L') INTO w,l;
 IF w IS DISTINCT FROM m.home_team_id OR l IS DISTINCT FROM m.away_team_id THEN RAISE EXCEPTION 'Penalty home winner mismatch'; END IF;
 UPDATE public.matches SET home_penalties=3,away_penalties=4 WHERE id=m.id;
 IF public.resolve_match_outcome(m.id,'W') IS DISTINCT FROM m.away_team_id THEN RAISE EXCEPTION 'Penalty away winner mismatch'; END IF;
 IF public.resolve_match_outcome(m.id,NULL) IS NOT NULL THEN RAISE EXCEPTION 'NULL outcome must return NULL'; END IF;
END $$;
ROLLBACK;
