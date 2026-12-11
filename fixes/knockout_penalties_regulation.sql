-- Apply only after resolve_match_outcome_null.sql, under deployment authorization.
BEGIN;
DO $fix$
DECLARE
    resolver regprocedure := 'public.resolve_match_outcome(text,text)'::regprocedure;
    operator_status regprocedure := 'public.operator_match_status(text,text,integer,integer)'::regprocedure;
    definition text;
    marker text;
BEGIN
    definition := pg_catalog.pg_get_functiondef(resolver);
    IF strpos(definition, 'WHEN p_outcome IS NULL OR p_outcome NOT IN') = 0 THEN
        RAISE EXCEPTION 'Apply resolve_match_outcome_null.sql first';
    END IF;
    marker := 'WHEN home_penalties > away_penalties';
    IF strpos(definition, 'WHEN phase = ''group'' OR home_penalties IS NULL') = 0 THEN
        IF strpos(definition, marker) = 0 THEN
            RAISE EXCEPTION 'Unexpected definition of %', resolver;
        END IF;
        EXECUTE replace(definition, marker,
            'WHEN phase = ''group'' OR home_penalties IS NULL OR away_penalties IS NULL
          OR home_penalties NOT BETWEEN 0 AND 99 OR away_penalties NOT BETWEEN 0 AND 99
          OR (greatest(home_penalties, away_penalties) > 5 AND abs(home_penalties - away_penalties) <> 1)
            THEN NULL
        ' || marker);
    END IF;

    definition := pg_catalog.pg_get_functiondef(operator_status);
    marker := 'OR p_home_penalties = p_away_penalties THEN';
    IF strpos(definition, 'greatest(p_home_penalties, p_away_penalties) > 5') = 0 THEN
        IF strpos(definition, marker) = 0 THEN
            RAISE EXCEPTION 'Unexpected definition of %', operator_status;
        END IF;
        EXECUTE replace(definition, marker,
            'OR p_home_penalties > 99 OR p_away_penalties > 99
               OR (greatest(p_home_penalties, p_away_penalties) > 5 AND abs(p_home_penalties - p_away_penalties) <> 1)
               ' || marker);
    END IF;
END
$fix$;
COMMIT;
