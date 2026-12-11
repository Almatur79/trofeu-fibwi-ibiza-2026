-- Disposable, unscheduled local fixture only. Every write is rolled back.
BEGIN;
DO $test$
DECLARE
    fixture public.matches%ROWTYPE;
    admin_id uuid := gen_random_uuid();
    penalties record;
BEGIN
    IF current_database() <> 'trofeu_cert_sql_reglamento'
       OR (SELECT count(*) FROM public.matches) <> 146
       OR EXISTS (SELECT 1 FROM public.matches WHERE kickoff_at IS NOT NULL) THEN
        RAISE EXCEPTION 'This test needs the disposable 146-match local fixture';
    END IF;
    SELECT * INTO STRICT fixture FROM public.matches
    WHERE phase = 'group' AND category_id = 'u9' AND status = 'scheduled'
    ORDER BY id LIMIT 1;
    INSERT INTO auth.users(id) VALUES (admin_id);
    INSERT INTO public.user_roles(user_id,role) VALUES (admin_id,'superadmin');
    PERFORM set_config('request.jwt.claim.sub',admin_id::text,true);
    PERFORM set_config('request.jwt.claims',json_build_object('sub',admin_id,'role','authenticated')::text,true);

    UPDATE public.matches SET phase='semifinal', status='live', scoring_mode='events',
        pitch_id='putxet1', home_score=1, away_score=1 WHERE id=fixture.id;
    FOR penalties IN SELECT * FROM (VALUES (7,4), (5,5), (null,4), (100,99)) p(home,away) LOOP
        BEGIN
            PERFORM public.operator_match_status(fixture.id,'finished',penalties.home,penalties.away);
            RAISE EXCEPTION 'RPC accepted invalid penalties';
        EXCEPTION WHEN raise_exception THEN
            IF SQLERRM <> 'Introduce el resultado de penaltis' THEN RAISE; END IF;
        END;
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM public.matches WHERE id=fixture.id AND status='live'
                   AND home_penalties IS NULL AND away_penalties IS NULL) THEN
        RAISE EXCEPTION 'Rejected requests changed the match';
    END IF;
    PERFORM public.operator_match_status(fixture.id,'finished',5,4);
    IF public.resolve_match_outcome(fixture.id,'W') IS DISTINCT FROM fixture.home_team_id THEN
        RAISE EXCEPTION 'Initial series winner was not resolved';
    END IF;
    UPDATE public.matches SET home_penalties=5, away_penalties=6 WHERE id=fixture.id;
    IF public.resolve_match_outcome(fixture.id,'W') IS DISTINCT FROM fixture.away_team_id
       OR public.resolve_match_outcome(fixture.id,'L') IS DISTINCT FROM fixture.home_team_id THEN
        RAISE EXCEPTION 'Sudden death winner or loser was not resolved';
    END IF;
    UPDATE public.matches SET home_penalties=7, away_penalties=4 WHERE id=fixture.id;
    IF public.resolve_match_outcome(fixture.id,'W') IS NOT NULL
       OR public.resolve_match_outcome(fixture.id,'L') IS NOT NULL THEN
        RAISE EXCEPTION 'An invalid stored shootout assigned a winner or loser';
    END IF;
    RAISE NOTICE 'Invalid inputs, atomic rejection, initial series, sudden death and stored invalid result verified';
END
$test$;
ROLLBACK;
