-- SOLO proyecto nuevo de pruebas. Sustituye abcdefghijklmnopqrst por su referencia.
begin;
do $$ begin
  if to_regclass('public.matches') is not null or to_regnamespace('trofeu_private') is not null then
    raise exception 'La semilla exige un proyecto nuevo sin tablas del torneo.';
  end if;
end $$;
create table public.user_roles (user_id uuid not null,role text not null,created_at timestamp with time zone default now() not null);
alter table public.user_roles enable row level security;
create table public.categories (id text not null,name text not null,birth_years text not null);
alter table public.categories enable row level security;
create table public.teams (id text not null,category_id text not null,name text not null,group_name text not null,crest_url text,photo_url text);
alter table public.teams enable row level security;
create table public.players (id uuid default gen_random_uuid() not null,team_id text not null,full_name text not null,shirt_number integer not null,published boolean default false not null);
alter table public.players enable row level security;
create table public.venues (id text not null,name text not null,address text not null,maps_url text not null);
alter table public.venues enable row level security;
create table public.pitches (id text not null,venue_id text not null,name text not null,formats integer[] not null,active boolean default true not null);
alter table public.pitches enable row level security;
create table public.matches (id text not null,category_id text not null,phase text not null,group_name text,home_team_id text,away_team_id text,home_source text,away_source text,kickoff_at timestamp with time zone,venue text,home_score integer,away_score integer,home_penalties integer,away_penalties integer,home_fair_play integer default 0 not null,away_fair_play integer default 0 not null,status text default 'scheduled'::text not null,updated_at timestamp with time zone default now() not null,pitch_id text,scoring_mode text default 'manual'::text not null);
alter table public.matches enable row level security;
create table public.match_events (id uuid default gen_random_uuid() not null,match_id text not null,team_id text not null,player_id uuid,event_type text not null,minute integer,created_by uuid default auth.uid() not null,created_at timestamp with time zone default now() not null,cancelled_at timestamp with time zone,cancelled_by uuid,request_id uuid default gen_random_uuid() not null);
alter table public.match_events enable row level security;
create table public.group_qualifications (category_id text not null,group_name text not null,position integer not null,team_id text not null,confirmed_by uuid not null,confirmed_at timestamp with time zone default now() not null);
alter table public.group_qualifications enable row level security;
create table public.field_assignments (user_id uuid not null,pitch_id text not null,assigned_at timestamp with time zone default now() not null,assigned_by uuid);
alter table public.field_assignments enable row level security;
alter table public.categories add constraint categories_pkey PRIMARY KEY (id);
alter table public.teams add constraint teams_pkey PRIMARY KEY (id);
alter table public.players add constraint players_pkey PRIMARY KEY (id);
alter table public.players add constraint players_team_id_shirt_number_key UNIQUE (team_id, shirt_number);
alter table public.matches add constraint matches_home_score_check CHECK ((home_score >= 0));
alter table public.matches add constraint matches_away_score_check CHECK ((away_score >= 0));
alter table public.matches add constraint matches_home_penalties_check CHECK ((home_penalties >= 0));
alter table public.matches add constraint matches_away_penalties_check CHECK ((away_penalties >= 0));
alter table public.matches add constraint matches_home_fair_play_check CHECK ((home_fair_play >= 0));
alter table public.matches add constraint matches_away_fair_play_check CHECK ((away_fair_play >= 0));
alter table public.matches add constraint matches_status_check CHECK ((status = ANY (ARRAY['scheduled'::text, 'live'::text, 'halftime'::text, 'finished'::text, 'suspended'::text, 'cancelled'::text])));
alter table public.matches add constraint matches_pkey PRIMARY KEY (id);
alter table public.user_roles add constraint user_roles_role_check CHECK ((role = ANY (ARRAY['superadmin'::text, 'admin'::text, 'competition'::text, 'field_operator'::text, 'communication'::text, 'advertising'::text])));
alter table public.user_roles add constraint user_roles_pkey PRIMARY KEY (user_id, role);
alter table public.venues add constraint venues_pkey PRIMARY KEY (id);
alter table public.pitches add constraint pitches_pkey PRIMARY KEY (id);
alter table public.match_events add constraint match_events_event_type_check CHECK ((event_type = ANY (ARRAY['goal'::text, 'own_goal'::text, 'yellow_card'::text, 'second_yellow'::text, 'red_card'::text])));
alter table public.match_events add constraint match_events_minute_check CHECK ((minute >= 0));
alter table public.match_events add constraint match_events_pkey PRIMARY KEY (id);
alter table public.matches add constraint matches_scoring_mode_check CHECK ((scoring_mode = ANY (ARRAY['manual'::text, 'events'::text])));
alter table public.group_qualifications add constraint group_qualifications_position_check CHECK (("position" > 0));
alter table public.group_qualifications add constraint group_qualifications_pkey PRIMARY KEY (category_id, group_name, "position");
alter table public.group_qualifications add constraint group_qualifications_category_id_team_id_key UNIQUE (category_id, team_id);
alter table public.field_assignments add constraint field_assignments_pkey PRIMARY KEY (user_id, pitch_id);
alter table public.teams add constraint teams_category_id_fkey FOREIGN KEY (category_id) REFERENCES categories(id);
alter table public.players add constraint players_team_id_fkey FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public.matches add constraint matches_category_id_fkey FOREIGN KEY (category_id) REFERENCES categories(id);
alter table public.matches add constraint matches_home_team_id_fkey FOREIGN KEY (home_team_id) REFERENCES teams(id);
alter table public.matches add constraint matches_away_team_id_fkey FOREIGN KEY (away_team_id) REFERENCES teams(id);
alter table public.user_roles add constraint user_roles_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public.pitches add constraint pitches_venue_id_fkey FOREIGN KEY (venue_id) REFERENCES venues(id);
alter table public.matches add constraint matches_pitch_id_fkey FOREIGN KEY (pitch_id) REFERENCES pitches(id);
alter table public.match_events add constraint match_events_match_id_fkey FOREIGN KEY (match_id) REFERENCES matches(id);
alter table public.match_events add constraint match_events_team_id_fkey FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public.match_events add constraint match_events_player_id_fkey FOREIGN KEY (player_id) REFERENCES players(id);
alter table public.match_events add constraint match_events_created_by_fkey FOREIGN KEY (created_by) REFERENCES auth.users(id);
alter table public.match_events add constraint match_events_cancelled_by_fkey FOREIGN KEY (cancelled_by) REFERENCES auth.users(id);
alter table public.group_qualifications add constraint group_qualifications_category_id_fkey FOREIGN KEY (category_id) REFERENCES categories(id);
alter table public.group_qualifications add constraint group_qualifications_team_id_fkey FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public.group_qualifications add constraint group_qualifications_confirmed_by_fkey FOREIGN KEY (confirmed_by) REFERENCES auth.users(id);
alter table public.field_assignments add constraint field_assignments_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public.field_assignments add constraint field_assignments_pitch_id_fkey FOREIGN KEY (pitch_id) REFERENCES pitches(id) ON DELETE CASCADE;
alter table public.field_assignments add constraint field_assignments_assigned_by_fkey FOREIGN KEY (assigned_by) REFERENCES auth.users(id);
CREATE UNIQUE INDEX players_team_shirt_unique ON public.players USING btree (team_id, shirt_number);
CREATE INDEX match_events_match_idx ON public.match_events USING btree (match_id);
CREATE INDEX match_events_player_idx ON public.match_events USING btree (player_id);
CREATE UNIQUE INDEX match_events_request_id_unique ON public.match_events USING btree (request_id);
set check_function_bodies=off;
CREATE OR REPLACE FUNCTION public.assign_knockout_teams(p_category_id text)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    v_updated integer;
BEGIN
    IF auth.uid() IS NULL
       OR NOT EXISTS (
           SELECT 1 FROM public.user_roles
           WHERE user_id = auth.uid()
           AND role = 'superadmin'
       ) THEN
        RAISE EXCEPTION 'Acceso no autorizado';
    END IF;

    WITH resolved AS (
        SELECT
            id,
            public.resolve_match_source(
                category_id, home_source
            ) AS home_id,
            public.resolve_match_source(
                category_id, away_source
            ) AS away_id
        FROM public.matches
        WHERE category_id = p_category_id
          AND phase <> 'group'
          AND status = 'scheduled'
    )
    UPDATE public.matches m
    SET home_team_id = r.home_id,
        away_team_id = r.away_id,
        updated_at = now()
    FROM resolved r
    WHERE m.id = r.id
      AND m.status = 'scheduled'
      AND m.home_team_id IS NULL
      AND m.away_team_id IS NULL
      AND m.home_score IS NULL
      AND m.away_score IS NULL
      AND r.home_id IS NOT NULL
      AND r.away_id IS NOT NULL
      AND r.home_id <> r.away_id;

    GET DIAGNOSTICS v_updated = ROW_COUNT;

    RETURN v_updated;
END;
$function$;
revoke all on function public.assign_knockout_teams(p_category_id text) from public,anon,authenticated;
grant execute on function public.assign_knockout_teams(p_category_id text) to authenticated;
CREATE OR REPLACE FUNCTION public.calculate_match_events(p_match_id text)
 RETURNS TABLE(home_goals bigint, away_goals bigint, home_fp bigint, away_fp bigint)
 LANGUAGE sql
 SET search_path TO ''
AS $function$
SELECT
    COUNT(*) FILTER (
        WHERE
        (e.event_type = 'goal'
         AND e.team_id = m.home_team_id)
        OR
        (e.event_type = 'own_goal'
         AND e.team_id = m.away_team_id)
    ),
    COUNT(*) FILTER (
        WHERE
        (e.event_type = 'goal'
         AND e.team_id = m.away_team_id)
        OR
        (e.event_type = 'own_goal'
         AND e.team_id = m.home_team_id)
    ),
    COALESCE(SUM(
        CASE WHEN e.team_id = m.home_team_id
        THEN CASE e.event_type
            WHEN 'yellow_card' THEN 1
            WHEN 'second_yellow' THEN 1
            WHEN 'red_card' THEN 3
            ELSE 0
        END ELSE 0 END
    ), 0),
    COALESCE(SUM(
        CASE WHEN e.team_id = m.away_team_id
        THEN CASE e.event_type
            WHEN 'yellow_card' THEN 1
            WHEN 'second_yellow' THEN 1
            WHEN 'red_card' THEN 3
            ELSE 0
        END ELSE 0 END
    ), 0)
FROM public.matches m
LEFT JOIN public.match_events e
    ON e.match_id = m.id
    AND e.cancelled_at IS NULL
WHERE m.id = p_match_id
AND public.can_manage_match(m.id)
GROUP BY m.id;
$function$;
revoke all on function public.calculate_match_events(p_match_id text) from public,anon,authenticated;
grant execute on function public.calculate_match_events(p_match_id text) to authenticated;
CREATE OR REPLACE FUNCTION public.can_manage_match(p_match_id text)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
    SELECT auth.uid() IS NOT NULL
    AND EXISTS (
        SELECT 1
        FROM public.matches m
        WHERE m.id = p_match_id
        AND (
            public.is_admin()
            OR (
                EXISTS (
                    SELECT 1
                    FROM public.user_roles r
                    WHERE r.user_id = auth.uid()
                    AND r.role = 'field_operator'
                )
                AND EXISTS (
                    SELECT 1
                    FROM public.field_assignments a
                    WHERE a.user_id = auth.uid()
                    AND a.pitch_id = m.pitch_id
                )
            )
        )
    );
$function$;
revoke all on function public.can_manage_match(p_match_id text) from public,anon,authenticated;
grant execute on function public.can_manage_match(p_match_id text) to authenticated;
CREATE OR REPLACE FUNCTION public.cancel_match_event(p_event_id uuid)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    v_match_id text;
    v_status text;
BEGIN
    SELECT match_id INTO v_match_id
    FROM public.match_events
    WHERE id = p_event_id;

    IF v_match_id IS NULL THEN
        RAISE EXCEPTION 'Evento no disponible';
    END IF;

    SELECT status INTO v_status
    FROM public.matches
    WHERE id = v_match_id
    FOR UPDATE;

    IF NOT public.can_manage_match(v_match_id) THEN
        RAISE EXCEPTION 'Acceso no autorizado';
    END IF;

    IF NOT public.is_admin()
       AND v_status NOT IN ('live', 'halftime')
    THEN
        RAISE EXCEPTION 'Partido no activo';
    END IF;

    UPDATE public.match_events
    SET cancelled_at = now(),
        cancelled_by = auth.uid()
    WHERE id = p_event_id
    AND cancelled_at IS NULL;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Evento ya anulado';
    END IF;
END;
$function$;
revoke all on function public.cancel_match_event(p_event_id uuid) from public,anon,authenticated;
grant execute on function public.cancel_match_event(p_event_id uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.confirm_group_qualification(p_category_id text, p_group_name text, p_team_ids text[])
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    v_expected integer;
BEGIN
    IF auth.uid() IS NULL
       OR NOT EXISTS (
           SELECT 1 FROM public.user_roles
           WHERE user_id = auth.uid()
           AND role = 'superadmin'
       ) THEN
        RAISE EXCEPTION 'Acceso no autorizado';
    END IF;

    PERFORM pg_catalog.pg_advisory_xact_lock(
        pg_catalog.hashtext(p_category_id),
        pg_catalog.hashtext(p_group_name)
    );

    IF NOT public.group_is_complete(
        p_category_id, p_group_name
    ) THEN
        RAISE EXCEPTION 'El grupo no ha finalizado';
    END IF;

    SELECT COUNT(*) INTO v_expected
    FROM public.teams
    WHERE category_id = p_category_id
      AND group_name = p_group_name;

    IF v_expected = 0
       OR p_team_ids IS NULL
       OR cardinality(p_team_ids) <> v_expected
       OR (
           SELECT COUNT(DISTINCT t)
           FROM unnest(p_team_ids) AS t
       ) <> v_expected THEN
        RAISE EXCEPTION 'Clasificacion incompleta o duplicada';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM unnest(p_team_ids) AS t(team_id)
        WHERE NOT EXISTS (
            SELECT 1 FROM public.teams x
            WHERE x.id = t.team_id
              AND x.category_id = p_category_id
              AND x.group_name = p_group_name
        )
    ) THEN
        RAISE EXCEPTION 'Equipo incorrecto';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.group_qualifications
        WHERE category_id = p_category_id
          AND group_name = p_group_name
    ) THEN
        RAISE EXCEPTION 'Grupo ya confirmado';
    END IF;

    INSERT INTO public.group_qualifications (
        category_id,
        group_name,
        position,
        team_id,
        confirmed_by
    )
    SELECT
        p_category_id,
        p_group_name,
        ord::integer,
        team_id,
        auth.uid()
    FROM unnest(p_team_ids)
    WITH ORDINALITY AS t(team_id, ord);
END;
$function$;
revoke all on function public.confirm_group_qualification(p_category_id text, p_group_name text, p_team_ids text[]) from public,anon,authenticated;
grant execute on function public.confirm_group_qualification(p_category_id text, p_group_name text, p_team_ids text[]) to authenticated;
CREATE OR REPLACE FUNCTION public.group_is_complete(p_category_id text, p_group_name text)
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO 'public'
AS $function$
    SELECT COUNT(*) > 0
       AND COUNT(*) = COUNT(*) FILTER (
           WHERE status = 'finished'
           AND home_score IS NOT NULL
           AND away_score IS NOT NULL
       )
    FROM public.matches
    WHERE category_id = p_category_id
      AND group_name = p_group_name
      AND phase = 'group';
$function$;
CREATE OR REPLACE FUNCTION public.is_admin()
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
    SELECT EXISTS (
        SELECT 1
        FROM public.user_roles
        WHERE user_id = auth.uid()
        AND role IN ('superadmin', 'admin')
    );
$function$;
revoke all on function public.is_admin() from public,anon,authenticated;
grant execute on function public.is_admin() to authenticated;
CREATE OR REPLACE FUNCTION public.operator_add_event(p_match_id text, p_team_id text, p_event_type text, p_minute integer, p_request_id uuid)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    v_match public.matches%ROWTYPE;
BEGIN
    SELECT * INTO v_match
    FROM public.matches
    WHERE id = p_match_id
    FOR UPDATE;

    IF NOT FOUND OR NOT public.can_manage_match(p_match_id) THEN
        RAISE EXCEPTION 'Acceso no autorizado';
    END IF;

    IF v_match.status <> 'live'
       OR v_match.scoring_mode <> 'events' THEN
        RAISE EXCEPTION 'Partido no activo';
    END IF;

    IF p_team_id IS NULL OR NOT (
        p_team_id = v_match.home_team_id
        OR p_team_id = v_match.away_team_id
    ) THEN
        RAISE EXCEPTION 'Equipo incorrecto';
    END IF;

    IF p_event_type IS NULL OR p_event_type NOT IN (
        'goal', 'own_goal', 'yellow_card',
        'second_yellow', 'red_card'
    ) THEN
        RAISE EXCEPTION 'Acontecimiento incorrecto';
    END IF;

    IF p_minute IS NOT NULL AND p_minute < 0 THEN
        RAISE EXCEPTION 'Minuto incorrecto';
    END IF;

    IF p_request_id IS NULL THEN
        RAISE EXCEPTION 'Solicitud incorrecta';
    END IF;

    INSERT INTO public.match_events (
        match_id, team_id, event_type,
        minute, created_by, request_id
    )
    VALUES (
        p_match_id, p_team_id, p_event_type,
        p_minute, auth.uid(), p_request_id
    )
    ON CONFLICT DO NOTHING;
END;
$function$;
revoke all on function public.operator_add_event(p_match_id text, p_team_id text, p_event_type text, p_minute integer, p_request_id uuid) from public,anon,authenticated;
grant execute on function public.operator_add_event(p_match_id text, p_team_id text, p_event_type text, p_minute integer, p_request_id uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.operator_match_status(p_match_id text, p_status text, p_home_penalties integer DEFAULT NULL::integer, p_away_penalties integer DEFAULT NULL::integer)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    v_match public.matches%ROWTYPE;
BEGIN
    SELECT * INTO v_match
    FROM public.matches
    WHERE id = p_match_id
    FOR UPDATE;

    IF NOT FOUND OR NOT public.can_manage_match(p_match_id) THEN
        RAISE EXCEPTION 'Acceso no autorizado';
    END IF;

    IF v_match.home_team_id IS NULL
       OR v_match.away_team_id IS NULL
       OR v_match.pitch_id IS NULL THEN
        RAISE EXCEPTION 'Partido sin asignar';
    END IF;

    IF p_status = 'live'
       AND v_match.status = 'scheduled' THEN

        IF v_match.home_score IS NOT NULL
           OR v_match.away_score IS NOT NULL
           OR EXISTS (
               SELECT 1 FROM public.match_events
               WHERE match_id = p_match_id
           ) THEN
            RAISE EXCEPTION 'Revisar marcador existente';
        END IF;

        UPDATE public.matches
        SET status = 'live',
            scoring_mode = 'events',
            home_score = 0,
            away_score = 0,
            home_fair_play = 0,
            away_fair_play = 0,
            updated_at = now()
        WHERE id = p_match_id;

    ELSIF (
        (v_match.status = 'live' AND p_status = 'halftime')
        OR
        (v_match.status = 'halftime' AND p_status = 'live')
    ) AND v_match.scoring_mode = 'events' THEN

        UPDATE public.matches
        SET status = p_status,
            updated_at = now()
        WHERE id = p_match_id;

    ELSIF p_status = 'finished'
       AND v_match.status = 'live'
       AND v_match.scoring_mode = 'events' THEN

        IF v_match.phase <> 'group'
           AND v_match.home_score = v_match.away_score THEN

            IF p_home_penalties IS NULL
               OR p_away_penalties IS NULL
               OR p_home_penalties < 0
               OR p_away_penalties < 0
               OR p_home_penalties = p_away_penalties THEN
                RAISE EXCEPTION 'Introduce el resultado de penaltis';
            END IF;

        ELSIF p_home_penalties IS NOT NULL
           OR p_away_penalties IS NOT NULL THEN
            RAISE EXCEPTION 'No corresponde tanda de penaltis';
        END IF;

        UPDATE public.matches
        SET status = 'finished',
            home_penalties = p_home_penalties,
            away_penalties = p_away_penalties,
            updated_at = now()
        WHERE id = p_match_id;

    ELSE
        RAISE EXCEPTION 'Cambio de estado no permitido';
    END IF;
END;
$function$;
revoke all on function public.operator_match_status(p_match_id text, p_status text, p_home_penalties integer, p_away_penalties integer) from public,anon,authenticated;
grant execute on function public.operator_match_status(p_match_id text, p_status text, p_home_penalties integer, p_away_penalties integer) to authenticated;
CREATE OR REPLACE FUNCTION public.resolve_match_outcome(p_match_id text, p_outcome text)
 RETURNS text
 LANGUAGE sql
 STABLE
 SET search_path TO 'public'
AS $function$
    SELECT CASE
        WHEN p_outcome NOT IN ('W', 'L')
            THEN NULL
        WHEN status <> 'finished'
            THEN NULL
        WHEN home_team_id IS NULL
          OR away_team_id IS NULL
          OR home_score IS NULL
          OR away_score IS NULL
            THEN NULL
        WHEN home_score > away_score
            THEN CASE WHEN p_outcome = 'W'
                THEN home_team_id ELSE away_team_id END
        WHEN away_score > home_score
            THEN CASE WHEN p_outcome = 'W'
                THEN away_team_id ELSE home_team_id END
        WHEN home_penalties > away_penalties
            THEN CASE WHEN p_outcome = 'W'
                THEN home_team_id ELSE away_team_id END
        WHEN away_penalties > home_penalties
            THEN CASE WHEN p_outcome = 'W'
                THEN away_team_id ELSE home_team_id END
        ELSE NULL
    END
    FROM public.matches
    WHERE id = p_match_id;
$function$;
CREATE OR REPLACE FUNCTION public.resolve_match_source(p_category_id text, p_source text)
 RETURNS text
 LANGUAGE plpgsql
 STABLE
 SET search_path TO 'public'
AS $function$
DECLARE
    v_team_id text;
BEGIN
    IF p_source IS NULL THEN
        RETURN NULL;
    END IF;

    IF p_source ~ '^[0-9]+[A-Z]$' THEN
        SELECT team_id INTO v_team_id
        FROM public.group_qualifications
        WHERE category_id = p_category_id
          AND group_name = right(p_source, 1)
          AND position = substring(
              p_source FROM '^[0-9]+'
          )::integer;

        RETURN v_team_id;
    END IF;

    IF p_source ~ '^[WL]:' THEN
        RETURN public.resolve_match_outcome(
            substring(p_source FROM 3),
            left(p_source, 1)
        );
    END IF;

    RETURN NULL;
END;
$function$;
CREATE OR REPLACE FUNCTION public.rls_auto_enable()
 RETURNS event_trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog'
AS $function$
DECLARE
  cmd record;
  tbl name;
BEGIN
  FOR cmd IN
    SELECT *
    FROM pg_event_trigger_ddl_commands()
    WHERE command_tag IN ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO')
      AND object_type IN ('table','partitioned table')
  LOOP
     IF cmd.schema_name IS NOT NULL AND cmd.schema_name IN ('public') AND cmd.schema_name NOT IN ('pg_catalog','information_schema') AND cmd.schema_name NOT LIKE 'pg_toast%' AND cmd.schema_name NOT LIKE 'pg_temp%' THEN
      BEGIN
        SELECT c.relname INTO tbl FROM pg_catalog.pg_class c WHERE c.oid = cmd.objid;
        EXECUTE format('alter table if exists %I.%I enable row level security', cmd.schema_name, tbl);
        RAISE LOG 'rls_auto_enable: enabled RLS on %', cmd.object_identity;
      EXCEPTION
        WHEN OTHERS THEN
          RAISE LOG 'rls_auto_enable: failed to enable RLS on %', cmd.object_identity;
      END;
     ELSE
        RAISE LOG 'rls_auto_enable: skip % (either system schema or not in enforced list: %.)', cmd.object_identity, cmd.schema_name;
     END IF;
  END LOOP;
END;
$function$;
CREATE OR REPLACE FUNCTION public.sync_match_events()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_match_id text;
BEGIN
  v_match_id := NEW.match_id;

  PERFORM 1
  FROM public.matches
  WHERE id = v_match_id
    AND scoring_mode = 'events'
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION
      'El partido no está en modo automático';
  END IF;

  UPDATE public.matches m
  SET
    home_score = c.home_goals::integer,
    away_score = c.away_goals::integer,
    home_fair_play = c.home_fp::integer,
    away_fair_play = c.away_fp::integer,
    updated_at = now()
  FROM public.calculate_match_events(v_match_id) c
  WHERE m.id = v_match_id
    AND m.scoring_mode = 'events';

  IF NOT FOUND THEN
    RAISE EXCEPTION
      'No se pudo actualizar el marcador';
  END IF;

  RETURN NEW;
END;
$function$;
revoke all on function public.sync_match_events() from public,anon,authenticated;
CREATE OR REPLACE FUNCTION public.validate_match_pitch()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
DECLARE
    required_format integer;
BEGIN
    IF NEW.pitch_id IS NULL THEN
        RETURN NEW;
    END IF;

    required_format := CASE lower(NEW.category_id)
        WHEN 'u9' THEN 8
        WHEN 'u10' THEN 8
        WHEN 'u11' THEN 7
        WHEN 'u12' THEN 7
        WHEN 'infantil' THEN 11
        WHEN 'cadete' THEN 11
        ELSE NULL
    END;

    IF NOT EXISTS (
        SELECT 1
        FROM public.pitches p
        WHERE p.id = NEW.pitch_id
        AND p.active = true
        AND required_format = ANY(p.formats)
    ) THEN
        RAISE EXCEPTION
        'Campo incompatible con la categoria del partido';
    END IF;

    RETURN NEW;
END;
$function$;
create policy read_own_roles on public.user_roles for SELECT to authenticated using ((user_id = auth.uid()));
create policy categories_admin on public.categories for ALL to authenticated using (is_admin()) with check (is_admin());
create policy categories_public_read on public.categories for SELECT to anon,authenticated using (true);
create policy teams_admin on public.teams for ALL to authenticated using (is_admin()) with check (is_admin());
create policy teams_public_read on public.teams for SELECT to anon,authenticated using (true);
create policy players_admin on public.players for ALL to authenticated using (is_admin()) with check (is_admin());
create policy venues_public_read on public.venues for SELECT to anon,authenticated using (true);
create policy pitches_public_read on public.pitches for SELECT to anon,authenticated using (true);
create policy matches_admin on public.matches for ALL to authenticated using (is_admin()) with check (is_admin());
create policy matches_public_read on public.matches for SELECT to anon,authenticated using (true);
create policy match_events_operator_read on public.match_events for SELECT to authenticated using (can_manage_match(match_id));
create policy match_events_admin_insert on public.match_events for INSERT to authenticated with check (((created_by = auth.uid()) AND (cancelled_at IS NULL) AND (cancelled_by IS NULL) AND (EXISTS ( SELECT 1
   FROM user_roles
  WHERE ((user_roles.user_id = auth.uid()) AND (user_roles.role = ANY (ARRAY['superadmin'::text, 'admin'::text]))))) AND (EXISTS ( SELECT 1
   FROM matches m
  WHERE ((m.id = match_events.match_id) AND ((match_events.team_id = m.home_team_id) OR (match_events.team_id = m.away_team_id))))) AND ((player_id IS NULL) OR (EXISTS ( SELECT 1
   FROM players p
  WHERE ((p.id = match_events.player_id) AND (p.team_id = match_events.team_id)))))));
create policy match_events_admin_read on public.match_events for SELECT to authenticated using ((EXISTS ( SELECT 1
   FROM user_roles
  WHERE ((user_roles.user_id = auth.uid()) AND (user_roles.role = ANY (ARRAY['superadmin'::text, 'admin'::text]))))));
create policy qualifications_admin_read on public.group_qualifications for SELECT to authenticated using (is_admin());
create policy field_assignments_superadmin on public.field_assignments for ALL to authenticated using ((EXISTS ( SELECT 1
   FROM user_roles
  WHERE ((user_roles.user_id = auth.uid()) AND (user_roles.role = 'superadmin'::text))))) with check ((EXISTS ( SELECT 1
   FROM user_roles
  WHERE ((user_roles.user_id = auth.uid()) AND (user_roles.role = 'superadmin'::text)))));
create policy field_assignments_own_read on public.field_assignments for SELECT to authenticated using ((user_id = auth.uid()));
grant SELECT on public.user_roles to authenticated;
grant SELECT on public.categories to anon;
grant INSERT on public.categories to authenticated;
grant SELECT on public.categories to authenticated;
grant UPDATE on public.categories to authenticated;
grant DELETE on public.categories to authenticated;
grant SELECT on public.teams to anon;
grant INSERT on public.teams to authenticated;
grant SELECT on public.teams to authenticated;
grant UPDATE on public.teams to authenticated;
grant DELETE on public.teams to authenticated;
grant INSERT on public.players to authenticated;
grant SELECT on public.players to authenticated;
grant UPDATE on public.players to authenticated;
grant DELETE on public.players to authenticated;
grant SELECT on public.venues to anon;
grant SELECT on public.venues to authenticated;
grant SELECT on public.pitches to anon;
grant SELECT on public.pitches to authenticated;
grant SELECT on public.matches to anon;
grant INSERT on public.matches to authenticated;
grant SELECT on public.matches to authenticated;
grant UPDATE on public.matches to authenticated;
grant DELETE on public.matches to authenticated;
grant INSERT on public.match_events to authenticated;
grant SELECT on public.match_events to authenticated;
grant TRUNCATE on public.group_qualifications to anon;
grant REFERENCES on public.group_qualifications to anon;
grant TRIGGER on public.group_qualifications to anon;
grant TRUNCATE on public.group_qualifications to authenticated;
grant REFERENCES on public.group_qualifications to authenticated;
grant TRIGGER on public.group_qualifications to authenticated;
grant INSERT on public.field_assignments to authenticated;
grant SELECT on public.field_assignments to authenticated;
grant UPDATE on public.field_assignments to authenticated;
grant DELETE on public.field_assignments to authenticated;
CREATE TRIGGER check_match_pitch BEFORE INSERT OR UPDATE OF pitch_id, category_id ON public.matches FOR EACH ROW EXECUTE FUNCTION validate_match_pitch();
CREATE TRIGGER sync_match_events_trigger AFTER INSERT OR UPDATE ON public.match_events FOR EACH ROW EXECUTE FUNCTION sync_match_events();
insert into public.categories (id,name,birth_years) values
('cadete','Cadete','2011-2012'),
('infantil','Infantil','2013-2014'),
('u10','Benjamín Sub-10','2017'),
('u11','Alevín Sub-11','2016'),
('u12','Alevín Sub-12','2015'),
('u9','Benjamín Sub-9','2018');

insert into public.teams (id,name,category_id,group_name) values
('cad-01','Blackburn Rovers FC','cadete','A'),
('cad-02','CD Génova','cadete','A'),
('cad-03','Sherdor FC Academy','cadete','A'),
('cad-04','UD Ibiza','cadete','A'),
('cad-05','SD Portmany A','cadete','A'),
('cad-06','Lokomotiv FC Academy','cadete','B'),
('cad-07','CD Madre Alberta','cadete','B'),
('cad-08','SD Ibiza','cadete','B'),
('cad-09','SD Portmany B','cadete','B'),
('inf-01','Sporting de Braga','infantil','A'),
('inf-02','CD San Cayetano','infantil','A'),
('inf-03','Sherdor FC Academy U13','infantil','A'),
('inf-04','UD Ibiza','infantil','A'),
('inf-05','SD Portmany A','infantil','A'),
('inf-06','UD Collerense','infantil','B'),
('inf-07','CE Constància','infantil','B'),
('inf-08','Sherdor FC Academy U14','infantil','B'),
('inf-09','SD Portmany Atlético','infantil','B'),
('inf-10','UE Sant Josep','infantil','B'),
('inf-11','SD Portmany B','infantil','B'),
('u10-01','Vitoria de Guimaraes','u10','A'),
('u10-02','SCR Peña Deportiva A','u10','A'),
('u10-03','SCR Peña Deportiva B','u10','A'),
('u10-04','SD Portmany','u10','A'),
('u11-01','FC Barcelona','u11','A'),
('u11-02','CD Génova','u11','A'),
('u11-03','CE Cide','u11','A'),
('u11-04','CF Sant Rafel','u11','A'),
('u11-05','UD Ibiza','u11','A'),
('u11-06','CD Puig d''en Valls B','u11','A'),
('u11-07','At. Baleares','u11','B'),
('u11-08','Ultimate Madrid','u11','B'),
('u11-09','CD Puig d''en Valls','u11','B'),
('u11-10','SD Ibiza','u11','B'),
('u11-11','SCR Peña Deportiva','u11','B'),
('u11-12','SD Portmany','u11','B'),
('u12-01','Elche CF','u12','A'),
('u12-02','Club Calcio Oldenburg','u12','A'),
('u12-03','UD Ibiza','u12','A'),
('u12-04','SD Portmany','u12','A'),
('u12-05','CD Guayarmina','u12','B'),
('u12-06','Sherdor FC Academy','u12','B'),
('u12-07','SD Ibiza','u12','B'),
('u12-08','PE Sant Jordi','u12','B'),
('u12-09','CF Sant Rafel','u12','B'),
('u9-01','AD Col. San Pedro','u9','A'),
('u9-02','UD Ibiza','u9','A'),
('u9-03','SD Portmany','u9','A'),
('u9-04','PE Sant Jordi','u9','A'),
('u9-05','Club Calcio Oldenburg','u9','A'),
('u9-06','A.D. Penya Independent','u9','A');

insert into public.venues (id,name,address,maps_url) values
('putxet','Estadio Municipal Es Putxet','Carrer des Jondal, 17, 07800 Eivissa','https://www.google.com/maps/dir/?api=1&destination=Estadio+Municipal+Es+Putxet+Eivissa'),
('antoni','Camp Municipal d''Esports de Sant Antoni','Cami General, 2, 07820 Sant Antoni de Portmany','https://www.google.com/maps/dir/?api=1&destination=Camp+Municipal+Esports+Sant+Antoni+Ibiza'),
('rafel','Camp de Futbol Sant Rafel','07816 Sant Rafel, Ibiza','https://www.google.com/maps/dir/?api=1&destination=Club+de+Futbol+Sant+Rafel+Ibiza'),
('josep','Camp de Futbol Sant Josep','Avinguda del Diputat Josep Ribas, 07830 Sant Josep','https://www.google.com/maps/dir/?api=1&destination=W894%2BC6+Sant+Josep+de+sa+Talaia'),
('kiko','Camp de Futbol Kiko Serra','07817 Sant Jordi de ses Salines','https://www.google.com/maps/dir/?api=1&destination=V9VM%2BJV+Sant+Jordi+de+ses+Salines');

insert into public.pitches (id,name,active,formats,venue_id) values
('putxet1','Es Putxet 1',true,array[7,8],'putxet'),
('putxet2','Es Putxet 2',true,array[7,8],'putxet'),
('antoni','Sant Antoni',true,array[11],'antoni'),
('rafel1','Sant Rafel 1',true,array[7,8],'rafel'),
('rafel2','Sant Rafel 2',true,array[7,8],'rafel'),
('josep1','Sant Josep 1',true,array[7,8],'josep'),
('josep2','Sant Josep 2',true,array[7,8],'josep'),
('kiko','Kiko Serra',true,array[11],'kiko');

insert into public.matches (id,phase,venue,status,pitch_id,group_name,kickoff_at,away_source,category_id,home_source,away_team_id,home_team_id,scoring_mode) values
('u9-01-vs-u9-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-06','u9-01','manual'),
('u9-01-vs-u9-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-05','u9-01','manual'),
('u9-01-vs-u9-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-04','u9-01','manual'),
('u9-01-vs-u9-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-03','u9-01','manual'),
('u9-02-vs-u9-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-06','u9-02','manual'),
('u9-02-vs-u9-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-05','u9-02','manual'),
('u9-02-vs-u9-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-04','u9-02','manual'),
('u9-02-vs-u9-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-03','u9-02','manual'),
('u9-03-vs-u9-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-06','u9-03','manual'),
('u9-03-vs-u9-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-05','u9-03','manual'),
('u9-03-vs-u9-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-04','u9-03','manual'),
('u9-04-vs-u9-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-06','u9-04','manual'),
('u9-04-vs-u9-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-05','u9-04','manual'),
('u9-05-vs-u9-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-06','u9-05','manual'),
('u10-01-vs-u10-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-04','u10-01','manual'),
('u10-01-vs-u10-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-03','u10-01','manual'),
('u10-01-vs-u10-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-02','u10-01','manual'),
('u10-02-vs-u10-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-04','u10-02','manual'),
('u10-02-vs-u10-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-03','u10-02','manual'),
('u10-03-vs-u10-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-04','u10-03','manual'),
('u11-01-vs-u11-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-06','u11-01','manual'),
('u11-01-vs-u11-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-05','u11-01','manual'),
('u11-01-vs-u11-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-04','u11-01','manual'),
('u11-01-vs-u11-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-03','u11-01','manual'),
('u11-01-vs-u11-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-02','u11-01','manual'),
('u11-02-vs-u11-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-06','u11-02','manual'),
('u11-02-vs-u11-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-05','u11-02','manual'),
('u11-02-vs-u11-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-04','u11-02','manual'),
('u11-02-vs-u11-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-03','u11-02','manual'),
('u11-03-vs-u11-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-06','u11-03','manual'),
('u11-03-vs-u11-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-05','u11-03','manual'),
('u11-03-vs-u11-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-04','u11-03','manual'),
('u11-04-vs-u11-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-06','u11-04','manual'),
('u11-04-vs-u11-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-05','u11-04','manual'),
('u11-05-vs-u11-06','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u11',NULL,'u11-06','u11-05','manual'),
('u11-07-vs-u11-12','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-12','u11-07','manual'),
('u11-07-vs-u11-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-11','u11-07','manual'),
('u11-07-vs-u11-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-10','u11-07','manual'),
('u11-07-vs-u11-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-09','u11-07','manual'),
('u11-07-vs-u11-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-08','u11-07','manual'),
('u11-08-vs-u11-12','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-12','u11-08','manual'),
('u11-08-vs-u11-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-11','u11-08','manual'),
('u11-08-vs-u11-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-10','u11-08','manual'),
('u11-08-vs-u11-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-09','u11-08','manual'),
('u11-09-vs-u11-12','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-12','u11-09','manual'),
('u11-09-vs-u11-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-11','u11-09','manual'),
('u11-09-vs-u11-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-10','u11-09','manual'),
('u11-10-vs-u11-12','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-12','u11-10','manual'),
('u11-10-vs-u11-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-11','u11-10','manual'),
('u11-11-vs-u11-12','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u11',NULL,'u11-12','u11-11','manual'),
('u12-01-vs-u12-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-04','u12-01','manual'),
('u12-01-vs-u12-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-03','u12-01','manual'),
('u12-01-vs-u12-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-02','u12-01','manual'),
('u12-02-vs-u12-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-04','u12-02','manual'),
('u12-02-vs-u12-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-03','u12-02','manual'),
('u12-03-vs-u12-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u12',NULL,'u12-04','u12-03','manual'),
('u12-05-vs-u12-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-09','u12-05','manual'),
('u12-05-vs-u12-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-08','u12-05','manual'),
('u12-05-vs-u12-07','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-07','u12-05','manual'),
('u12-05-vs-u12-06','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-06','u12-05','manual'),
('u12-06-vs-u12-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-09','u12-06','manual'),
('u12-06-vs-u12-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-08','u12-06','manual'),
('u12-06-vs-u12-07','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-07','u12-06','manual'),
('u12-07-vs-u12-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-09','u12-07','manual'),
('u12-07-vs-u12-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-08','u12-07','manual'),
('u12-08-vs-u12-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'u12',NULL,'u12-09','u12-08','manual'),
('inf-01-vs-inf-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-05','inf-01','manual'),
('inf-01-vs-inf-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-04','inf-01','manual'),
('inf-01-vs-inf-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-03','inf-01','manual'),
('inf-01-vs-inf-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-02','inf-01','manual'),
('inf-02-vs-inf-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-05','inf-02','manual'),
('inf-02-vs-inf-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-04','inf-02','manual'),
('inf-02-vs-inf-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-03','inf-02','manual'),
('inf-03-vs-inf-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-05','inf-03','manual'),
('inf-03-vs-inf-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-04','inf-03','manual'),
('inf-04-vs-inf-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'infantil',NULL,'inf-05','inf-04','manual'),
('inf-06-vs-inf-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-11','inf-06','manual'),
('inf-06-vs-inf-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-10','inf-06','manual'),
('inf-06-vs-inf-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-09','inf-06','manual'),
('inf-06-vs-inf-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-08','inf-06','manual'),
('inf-06-vs-inf-07','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-07','inf-06','manual'),
('inf-07-vs-inf-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-11','inf-07','manual'),
('inf-07-vs-inf-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-10','inf-07','manual'),
('inf-07-vs-inf-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-09','inf-07','manual'),
('inf-07-vs-inf-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-08','inf-07','manual'),
('inf-08-vs-inf-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-11','inf-08','manual'),
('inf-08-vs-inf-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-10','inf-08','manual'),
('inf-08-vs-inf-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-09','inf-08','manual'),
('inf-09-vs-inf-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-11','inf-09','manual'),
('inf-09-vs-inf-10','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-10','inf-09','manual'),
('inf-10-vs-inf-11','group',NULL,'scheduled',NULL,'B',NULL,NULL,'infantil',NULL,'inf-11','inf-10','manual'),
('cad-01-vs-cad-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-05','cad-01','manual'),
('cad-01-vs-cad-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-04','cad-01','manual'),
('cad-01-vs-cad-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-03','cad-01','manual'),
('cad-01-vs-cad-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-02','cad-01','manual'),
('cad-02-vs-cad-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-05','cad-02','manual'),
('cad-02-vs-cad-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-04','cad-02','manual'),
('cad-02-vs-cad-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-03','cad-02','manual'),
('cad-03-vs-cad-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-05','cad-03','manual'),
('cad-03-vs-cad-04','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-04','cad-03','manual'),
('cad-04-vs-cad-05','group',NULL,'scheduled',NULL,'A',NULL,NULL,'cadete',NULL,'cad-05','cad-04','manual'),
('cad-06-vs-cad-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-09','cad-06','manual'),
('cad-06-vs-cad-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-08','cad-06','manual'),
('cad-06-vs-cad-07','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-07','cad-06','manual'),
('cad-07-vs-cad-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-09','cad-07','manual'),
('cad-07-vs-cad-08','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-08','cad-07','manual'),
('cad-08-vs-cad-09','group',NULL,'scheduled',NULL,'B',NULL,NULL,'cadete',NULL,'cad-09','cad-08','manual'),
('u10-04-vs-u10-01','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-01','u10-04','manual'),
('u10-03-vs-u10-01','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-01','u10-03','manual'),
('u10-02-vs-u10-01','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-01','u10-02','manual'),
('u10-04-vs-u10-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-02','u10-04','manual'),
('u10-03-vs-u10-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-02','u10-03','manual'),
('u10-04-vs-u10-03','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u10',NULL,'u10-03','u10-04','manual'),
('u9-sf1','semifinal',NULL,'scheduled',NULL,NULL,NULL,'4A','u9','1A',NULL,NULL,'manual'),
('u9-sf2','semifinal',NULL,'scheduled',NULL,NULL,NULL,'3A','u9','2A',NULL,NULL,'manual'),
('u11-sf1','semifinal',NULL,'scheduled',NULL,NULL,NULL,'2B','u11','1A',NULL,NULL,'manual'),
('u12-sf1','semifinal',NULL,'scheduled',NULL,NULL,NULL,'2B','u12','1A',NULL,NULL,'manual'),
('infantil-sf1','semifinal',NULL,'scheduled',NULL,NULL,NULL,'2B','infantil','1A',NULL,NULL,'manual'),
('cadete-sf1','semifinal',NULL,'scheduled',NULL,NULL,NULL,'2B','cadete','1A',NULL,NULL,'manual'),
('u11-sf2','semifinal',NULL,'scheduled',NULL,NULL,NULL,'1B','u11','2A',NULL,NULL,'manual'),
('u12-sf2','semifinal',NULL,'scheduled',NULL,NULL,NULL,'1B','u12','2A',NULL,NULL,'manual'),
('infantil-sf2','semifinal',NULL,'scheduled',NULL,NULL,NULL,'1B','infantil','2A',NULL,NULL,'manual'),
('cadete-sf2','semifinal',NULL,'scheduled',NULL,NULL,NULL,'1B','cadete','2A',NULL,NULL,'manual'),
('u9-final','final',NULL,'scheduled',NULL,NULL,NULL,'W:u9-sf2','u9','W:u9-sf1',NULL,NULL,'manual'),
('u11-final','final',NULL,'scheduled',NULL,NULL,NULL,'W:u11-sf2','u11','W:u11-sf1',NULL,NULL,'manual'),
('u12-final','final',NULL,'scheduled',NULL,NULL,NULL,'W:u12-sf2','u12','W:u12-sf1',NULL,NULL,'manual'),
('infantil-final','final',NULL,'scheduled',NULL,NULL,NULL,'W:infantil-sf2','infantil','W:infantil-sf1',NULL,NULL,'manual'),
('cadete-final','final',NULL,'scheduled',NULL,NULL,NULL,'W:cadete-sf2','cadete','W:cadete-sf1',NULL,NULL,'manual'),
('u9-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'L:u9-sf2','u9','L:u9-sf1',NULL,NULL,'manual'),
('u11-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'L:u11-sf2','u11','L:u11-sf1',NULL,NULL,'manual'),
('u12-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'L:u12-sf2','u12','L:u12-sf1',NULL,NULL,'manual'),
('infantil-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'L:infantil-sf2','infantil','L:infantil-sf1',NULL,NULL,'manual'),
('cadete-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'L:cadete-sf2','cadete','L:cadete-sf1',NULL,NULL,'manual'),
('u10-final','final',NULL,'scheduled',NULL,NULL,NULL,'2A','u10','1A',NULL,NULL,'manual'),
('u10-third','third_place',NULL,'scheduled',NULL,NULL,NULL,'4A','u10','3A',NULL,NULL,'manual'),
('u12-c1','consolation',NULL,'scheduled',NULL,NULL,NULL,'3B','u12','3A',NULL,NULL,'manual'),
('u12-c2','consolation',NULL,'scheduled',NULL,NULL,NULL,'4B','u12','4A',NULL,NULL,'manual'),
('u12-c3','consolation',NULL,'scheduled',NULL,NULL,NULL,'5B','u12','3A',NULL,NULL,'manual'),
('u12-c4','consolation',NULL,'scheduled',NULL,NULL,NULL,'5B','u12','4A',NULL,NULL,'manual'),
('inf-c1','consolation',NULL,'scheduled',NULL,NULL,NULL,'3B','infantil','3A',NULL,NULL,'manual'),
('inf-c2','consolation',NULL,'scheduled',NULL,NULL,NULL,'5A','infantil','4A',NULL,NULL,'manual'),
('cad-c1','consolation',NULL,'scheduled',NULL,NULL,NULL,'3B','cadete','3A',NULL,NULL,'manual'),
('cad-c2','consolation',NULL,'scheduled',NULL,NULL,NULL,'4B','cadete','4A',NULL,NULL,'manual'),
('cad-c3','consolation',NULL,'scheduled',NULL,NULL,NULL,'3B','cadete','5A',NULL,NULL,'manual'),
('cad-c4','consolation',NULL,'scheduled',NULL,NULL,NULL,'4B','cadete','5A',NULL,NULL,'manual'),
('u9-01-vs-u9-02','group',NULL,'scheduled',NULL,'A',NULL,NULL,'u9',NULL,'u9-02','u9-01','manual');



set local lock_timeout='8s';
-- La política qualifications_admin_read limita las lecturas a admin/superadmin.
revoke truncate, references, trigger on public.group_qualifications from anon, authenticated;
grant select on public.group_qualifications to authenticated;


-- Instalar después del ajuste de privilegios y antes de publicar con el planificador.

set local lock_timeout='8s';
lock table public.matches, public.players, public.match_events, public.group_qualifications
  in share row exclusive mode;
do $guard$
begin
  if (select count(*) from public.matches)<>146
     or exists (select 1 from public.matches where status<>'scheduled' or scoring_mode<>'manual'
                or num_nonnulls(home_score,away_score,home_penalties,away_penalties)>0)
     or exists (select 1 from public.players)
     or exists (select 1 from public.match_events)
     or exists (select 1 from public.group_qualifications) then
    raise exception 'La integración inicial requiere inventario íntegro y sin actividad.';
  end if;
end $guard$;
create role trofeu_worker nologin;
create schema trofeu_private;
revoke all on schema trofeu_private from public,anon,authenticated;
grant usage on schema trofeu_private,public to trofeu_worker;

create table trofeu_private.workspace (
            id integer primary key check(id=1), revision integer not null,
            draft text not null, published text
        );
        create table trofeu_private.field_assignments (
            user_id text not null, pitch_id text not null, primary key (user_id,pitch_id)
        );
        create table trofeu_private.catalog (
            kind text not null, id text not null, payload text not null, primary key (kind,id)
        );
        create table trofeu_private.scores (id text primary key, payload text not null);
        create table trofeu_private.players (id text primary key, team text not null, payload text not null);
        create table trofeu_private.match_events (id text primary key, match_id text not null, recorded text not null, payload text not null);
        create table trofeu_private.published_versions (
            revision integer primary key, book text not null
        );
        create table trofeu_private.revoked_tokens (digest text primary key, expires integer not null);
        create table trofeu_private.official (id text primary key, payload text not null);
        create table trofeu_private.history (
            revision integer primary key, actor text not null, action text not null,
            created text not null default (to_char(now() at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"')),
            undo_state text
        );

create table trofeu_private.initial_schedule as
select id,kickoff_at,pitch_id,venue,updated_at from public.matches;
alter table trofeu_private.initial_schedule add primary key(id);

create table trofeu_private.corrections (
  id bigint generated always as identity primary key,
  match_id text not null, actor uuid not null, reason text not null check(length(reason) between 5 and 300),
  prior_score jsonb not null, prior_group jsonb, created_at timestamptz not null default now()
);
create table trofeu_private.incidents (
  id bigint generated always as identity primary key, actor uuid not null, pitch text not null,
  starts integer not null check(starts between 0 and 4319),
  ends integer not null check(ends>starts and ends<=4320),
  description text not null check(length(description) between 5 and 300),
  created_at timestamptz not null default now()
);
do $rls$
declare item record;
begin
  for item in select tablename from pg_tables where schemaname='trofeu_private' loop
    execute format('alter table trofeu_private.%I enable row level security',item.tablename);
    execute format('revoke all on table trofeu_private.%I from public,anon,authenticated',item.tablename);
    execute format('create policy worker_only on trofeu_private.%I to trofeu_worker using (true) with check (true)',item.tablename);
  end loop;
end $rls$;
grant select,insert,update,delete on all tables in schema trofeu_private to trofeu_worker;
grant usage on all sequences in schema trofeu_private to trofeu_worker;
revoke update,delete on trofeu_private.corrections,trofeu_private.incidents from trofeu_worker;
revoke insert,update,delete on trofeu_private.initial_schedule from trofeu_worker;

-- Single write path for records requiring version and dependency checks.
revoke insert,update,delete on public.matches,public.match_events,public.players,
  public.user_roles,public.field_assignments,public.group_qualifications from anon,authenticated;
revoke execute on function public.operator_match_status(text,text,integer,integer),
  public.operator_add_event(text,text,text,integer,uuid),public.cancel_match_event(uuid),
  public.confirm_group_qualification(text,text,text[]),public.assign_knockout_teams(text)
  from public,anon,authenticated;
grant select on public.categories,public.teams,public.venues,public.pitches,public.matches,
  public.user_roles,public.field_assignments,public.players,public.match_events,public.group_qualifications to trofeu_worker;
grant update(kickoff_at,pitch_id,venue,updated_at,status,scoring_mode,home_score,away_score,
  home_fair_play,away_fair_play,home_penalties,away_penalties,home_team_id,away_team_id)
  on public.matches to trofeu_worker;
grant insert,delete on public.field_assignments,public.user_roles,public.group_qualifications to trofeu_worker;
grant insert,update(full_name) on public.players to trofeu_worker;
grant insert,update(cancelled_at,cancelled_by) on public.match_events to trofeu_worker;
-- The legacy event trigger calls this predicate while recalculating the score.
create or replace function public.can_manage_match(p_match_id text)
returns boolean language sql stable security definer set search_path='' as $fn$
  select auth.uid() is not null and exists (
    select 1 from public.matches m where m.id=p_match_id and exists (
      select 1 from public.user_roles r where r.user_id=auth.uid() and
       (r.role in ('admin','superadmin','competition') or
        (r.role='field_operator' and exists (
          select 1 from public.field_assignments a where a.user_id=r.user_id and a.pitch_id=m.pitch_id
        )))
    )
  )
$fn$;
create policy worker_matches on public.matches to trofeu_worker using (true) with check (true);
create policy worker_players on public.players to trofeu_worker using (true) with check (true);
create policy worker_events on public.match_events to trofeu_worker using (true) with check (true);
create policy worker_fields on public.field_assignments to trofeu_worker using (true) with check (true);
create policy worker_roles on public.user_roles to trofeu_worker using (true) with check (true);
create policy worker_groups on public.group_qualifications to trofeu_worker using (true) with check (true);
create policy worker_pitches on public.pitches for select to trofeu_worker using (true);
create policy worker_categories on public.categories for select to trofeu_worker using (true);
create policy worker_teams on public.teams for select to trofeu_worker using (true);
create policy worker_venues on public.venues for select to trofeu_worker using (true);

create table public.trofeu_content (
  id uuid primary key default gen_random_uuid(), kind text not null check(kind in ('news','notice','sponsor','advertisement')),
  title text not null check(length(title) between 1 and 120),
  body text not null check(length(body)<=3000),
  url text check(url is null or (length(url)<=400 and url like 'https://%')),
  published boolean not null default false, revision bigint not null default 1,
  updated_at timestamptz not null default clock_timestamp()
);
alter table public.trofeu_content enable row level security;
revoke all on public.trofeu_content from public,anon,authenticated;
grant select on public.trofeu_content to anon,authenticated;
grant select,insert,update on public.trofeu_content to trofeu_worker;
create policy visible_content on public.trofeu_content for select to anon,authenticated using (published);
create policy managed_content on public.trofeu_content for select to authenticated using (
  exists (select 1 from public.user_roles r where r.user_id=(select auth.uid()) and
    (r.role='superadmin' or (r.role='communication' and kind in ('news','notice'))
                         or (r.role='advertising' and kind in ('sponsor','advertisement'))))
);
create policy worker_content_read on public.trofeu_content for select to trofeu_worker using (true);
create policy worker_content_insert on public.trofeu_content for insert to trofeu_worker with check (
  exists (select 1 from public.user_roles r where r.user_id=(select auth.uid()) and
    (r.role='superadmin' or (r.role='communication' and kind in ('news','notice'))
                         or (r.role='advertising' and kind in ('sponsor','advertisement'))))
);
create policy worker_content_update on public.trofeu_content for update to trofeu_worker using (
  exists (select 1 from public.user_roles r where r.user_id=(select auth.uid()) and
    (r.role='superadmin' or (r.role='communication' and kind in ('news','notice'))
                         or (r.role='advertising' and kind in ('sponsor','advertisement'))))
) with check (
  exists (select 1 from public.user_roles r where r.user_id=(select auth.uid()) and
    (r.role='superadmin' or (r.role='communication' and kind in ('news','notice'))
                         or (r.role='advertising' and kind in ('sponsor','advertisement'))))
);

insert into trofeu_private.workspace (id,revision,draft) values
(1,0,'{"book": {"cad-01-vs-cad-02": [870, 0, "putxet", 0], "cad-01-vs-cad-03": [2200, 1, "canto", 0], "cad-01-vs-cad-04": [2040, 1, "canto", 0], "cad-01-vs-cad-05": [3420, 3, "putxet", 0], "cad-02-vs-cad-03": [1980, 1, "canto", 0], "cad-02-vs-cad-04": [2480, 2, "canto", 0], "cad-02-vs-cad-05": [2370, 2, "canto", 0], "cad-03-vs-cad-04": [3420, 3, "kiko", 0], "cad-03-vs-cad-05": [2095, 1, "canto", 0], "cad-04-vs-cad-05": [2590, 2, "canto", 0], "cad-06-vs-cad-07": [871, 0, "antoni", 0], "cad-06-vs-cad-08": [976, 0, "antoni", 0], "cad-06-vs-cad-09": [3420, 3, "josep", 0], "cad-07-vs-cad-08": [3422, 3, "antoni", 0], "cad-07-vs-cad-09": [2535, 2, "canto", 0], "cad-08-vs-cad-09": [2425, 2, "canto", 0], "cad-c1": [3542, 3, "antoni", 0], "cad-c2": [3810, 4, "kiko", 0], "cad-c3": [3810, 4, "antoni", 0], "cad-c4": [3535, 3, "josep", 0], "cadete-final": [3810, 4, "putxet", 0], "cadete-sf1": [3535, 3, "putxet", 0], "cadete-sf2": [3540, 3, "kiko", 0], "cadete-third": [3875, 4, "putxet", 0], "inf-01-vs-inf-02": [870, 0, "kiko", 0], "inf-01-vs-inf-03": [2145, 1, "putxet", 0], "inf-01-vs-inf-04": [2035, 1, "putxet", 0], "inf-01-vs-inf-05": [2370, 2, "putxet", 0], "inf-02-vs-inf-03": [975, 0, "kiko", 0], "inf-02-vs-inf-04": [3475, 3, "rafel", 0], "inf-02-vs-inf-05": [2485, 2, "putxet", 0], "inf-03-vs-inf-04": [2540, 2, "putxet", 0], "inf-03-vs-inf-05": [3480, 3, "kiko", 0], "inf-04-vs-inf-05": [1030, 0, "kiko", 0], "inf-06-vs-inf-07": [920, 0, "josep", 0], "inf-06-vs-inf-08": [3482, 3, "antoni", 0], "inf-06-vs-inf-09": [2590, 2, "kiko", 0], "inf-06-vs-inf-10": [2040, 1, "kiko", 0], "inf-06-vs-inf-11": [2425, 2, "kiko", 0], "inf-07-vs-inf-08": [1980, 1, "kiko", 0], "inf-07-vs-inf-09": [2480, 2, "kiko", 0], "inf-07-vs-inf-10": [3530, 3, "rafel", 0], "inf-07-vs-inf-11": [2100, 1, "kiko", 0], "inf-08-vs-inf-09": [975, 0, "josep", 0], "inf-08-vs-inf-10": [2160, 1, "kiko", 0], "inf-08-vs-inf-11": [2535, 2, "kiko", 0], "inf-09-vs-inf-10": [2370, 2, "kiko", 0], "inf-09-vs-inf-11": [3420, 3, "rafel", 0], "inf-10-vs-inf-11": [1030, 0, "josep", 0], "inf-c1": [3635, 3, "antoni", 0], "inf-c2": [3866, 4, "rafel", 0], "infantil-final": [3916, 4, "antoni", 0], "infantil-sf1": [3635, 3, "rafel", 0], "infantil-sf2": [3810, 4, "rafel", 0], "infantil-third": [3922, 4, "rafel", 0], "u10-01-vs-u10-02": [2130, 1, "rafel", 1], "u10-01-vs-u10-03": [2425, 2, "rafel", 2], "u10-01-vs-u10-04": [3478, 3, "canto", 2], "u10-02-vs-u10-01": [2035, 1, "rafel", 2], "u10-02-vs-u10-03": [980, 0, "canto", 2], "u10-02-vs-u10-04": [2480, 2, "rafel", 2], "u10-03-vs-u10-01": [3645, 3, "canto", 1], "u10-03-vs-u10-02": [3480, 3, "putxet", 2], "u10-03-vs-u10-04": [1981, 1, "rafel", 1], "u10-04-vs-u10-01": [970, 0, "canto", 1], "u10-04-vs-u10-02": [3590, 3, "canto", 1], "u10-04-vs-u10-03": [2575, 2, "rafel", 1], "u10-final": [3867, 4, "josep", 2], "u10-third": [3867, 4, "canto", 1], "u11-01-vs-u11-02": [1035, 0, "rafel", 2], "u11-01-vs-u11-03": [2485, 2, "josep", 1], "u11-01-vs-u11-04": [2390, 2, "josep", 2], "u11-01-vs-u11-05": [940, 0, "rafel", 1], "u11-01-vs-u11-06": [2055, 1, "josep", 2], "u11-02-vs-u11-03": [3425, 3, "canto", 1], "u11-02-vs-u11-04": [2595, 2, "josep", 1], "u11-02-vs-u11-05": [2110, 1, "josep", 2], "u11-02-vs-u11-06": [2205, 1, "josep", 1], "u11-03-vs-u11-04": [870, 0, "rafel", 2], "u11-03-vs-u11-05": [2375, 2, "josep", 1], "u11-03-vs-u11-06": [2595, 2, "josep", 2], "u11-04-vs-u11-05": [2205, 1, "josep", 2], "u11-04-vs-u11-06": [3420, 3, "canto", 2], "u11-05-vs-u11-06": [1035, 0, "rafel", 1], "u11-07-vs-u11-08": [870, 0, "canto", 2], "u11-07-vs-u11-09": [2040, 1, "josep", 1], "u11-07-vs-u11-10": [3535, 3, "canto", 1], "u11-07-vs-u11-11": [1035, 0, "canto", 2], "u11-07-vs-u11-12": [2445, 2, "josep", 2], "u11-08-vs-u11-09": [2540, 2, "josep", 1], "u11-08-vs-u11-10": [1985, 1, "josep", 1], "u11-08-vs-u11-11": [2430, 2, "josep", 1], "u11-08-vs-u11-12": [3533, 3, "canto", 2], "u11-09-vs-u11-10": [1025, 0, "canto", 1], "u11-09-vs-u11-11": [2150, 1, "josep", 1], "u11-09-vs-u11-12": [925, 0, "canto", 2], "u11-10-vs-u11-11": [915, 0, "canto", 1], "u11-10-vs-u11-12": [2095, 1, "josep", 1], "u11-11-vs-u11-12": [2540, 2, "josep", 2], "u11-final": [3936, 4, "putxet", 2], "u11-sf1": [3643, 3, "putxet", 2], "u11-sf2": [3643, 3, "canto", 2], "u11-third": [3936, 4, "putxet", 1], "u12-01-vs-u12-02": [2090, 1, "putxet", 2], "u12-01-vs-u12-03": [1980, 1, "putxet", 1], "u12-01-vs-u12-04": [3480, 3, "canto", 1], "u12-02-vs-u12-03": [3585, 3, "rafel", 1], "u12-02-vs-u12-04": [1980, 1, "putxet", 2], "u12-03-vs-u12-04": [2205, 1, "putxet", 2], "u12-05-vs-u12-06": [870, 0, "josep", 1], "u12-05-vs-u12-07": [3588, 3, "canto", 2], "u12-05-vs-u12-08": [2595, 2, "putxet", 2], "u12-05-vs-u12-09": [2430, 2, "putxet", 1], "u12-06-vs-u12-07": [2205, 1, "putxet", 1], "u12-06-vs-u12-08": [2430, 2, "putxet", 2], "u12-06-vs-u12-09": [2595, 2, "putxet", 1], "u12-07-vs-u12-08": [870, 0, "josep", 2], "u12-07-vs-u12-09": [2095, 1, "putxet", 1], "u12-08-vs-u12-09": [3585, 3, "rafel", 2], "u12-c1": [3924, 4, "canto", 2], "u12-c2": [3818, 4, "josep", 1], "u12-c3": [3810, 4, "josep", 2], "u12-c4": [3928, 4, "josep", 2], "u12-final": [3936, 4, "josep", 1], "u12-sf1": [3810, 4, "canto", 1], "u12-sf2": [3810, 4, "canto", 2], "u12-third": [3924, 4, "canto", 1], "u9-01-vs-u9-02": [930, 0, "putxet", 2], "u9-01-vs-u9-03": [1025, 0, "putxet", 2], "u9-01-vs-u9-04": [2595, 2, "rafel", 2], "u9-01-vs-u9-05": [3480, 3, "putxet", 1], "u9-01-vs-u9-06": [2500, 2, "rafel", 1], "u9-02-vs-u9-03": [2535, 2, "rafel", 2], "u9-02-vs-u9-04": [3480, 3, "josep", 2], "u9-02-vs-u9-05": [2185, 1, "rafel", 1], "u9-02-vs-u9-06": [2405, 2, "rafel", 1], "u9-03-vs-u9-04": [930, 0, "putxet", 1], "u9-03-vs-u9-05": [2370, 2, "rafel", 2], "u9-03-vs-u9-06": [3480, 3, "josep", 1], "u9-04-vs-u9-05": [2075, 1, "rafel", 1], "u9-04-vs-u9-06": [1980, 1, "rafel", 2], "u9-05-vs-u9-06": [1016, 0, "putxet", 1], "u9-final": [3875, 4, "josep", 1], "u9-sf1": [3596, 3, "josep", 1], "u9-sf2": [3596, 3, "josep", 2], "u9-third": [3867, 4, "canto", 2]}, "locks": [], "closures": []}');
insert into trofeu_private.catalog (kind,id,payload) values
('categories','cadete','{"id": "cadete", "name": "Cadete", "birth_years": "2011-2012"}'),
('categories','infantil','{"id": "infantil", "name": "Infantil", "birth_years": "2013-2014"}'),
('categories','u10','{"id": "u10", "name": "Benjamín Sub-10", "birth_years": "2017"}'),
('categories','u11','{"id": "u11", "name": "Alevín Sub-11", "birth_years": "2016"}'),
('categories','u12','{"id": "u12", "name": "Alevín Sub-12", "birth_years": "2015"}'),
('categories','u9','{"id": "u9", "name": "Benjamín Sub-9", "birth_years": "2018"}'),
('teams','cad-01','{"id": "cad-01", "category_id": "cadete", "name": "Blackburn Rovers FC", "group_name": "A"}'),
('teams','cad-02','{"id": "cad-02", "category_id": "cadete", "name": "CD Génova", "group_name": "A"}'),
('teams','cad-03','{"id": "cad-03", "category_id": "cadete", "name": "Sherdor FC Academy", "group_name": "A"}'),
('teams','cad-04','{"id": "cad-04", "category_id": "cadete", "name": "UD Ibiza", "group_name": "A"}'),
('teams','cad-05','{"id": "cad-05", "category_id": "cadete", "name": "SD Portmany A", "group_name": "A"}'),
('teams','cad-06','{"id": "cad-06", "category_id": "cadete", "name": "Lokomotiv FC Academy", "group_name": "B"}'),
('teams','cad-07','{"id": "cad-07", "category_id": "cadete", "name": "CD Madre Alberta", "group_name": "B"}'),
('teams','cad-08','{"id": "cad-08", "category_id": "cadete", "name": "SD Ibiza", "group_name": "B"}'),
('teams','cad-09','{"id": "cad-09", "category_id": "cadete", "name": "SD Portmany B", "group_name": "B"}'),
('teams','inf-01','{"id": "inf-01", "category_id": "infantil", "name": "Sporting de Braga", "group_name": "A"}'),
('teams','inf-02','{"id": "inf-02", "category_id": "infantil", "name": "CD San Cayetano", "group_name": "A"}'),
('teams','inf-03','{"id": "inf-03", "category_id": "infantil", "name": "Sherdor FC Academy U13", "group_name": "A"}'),
('teams','inf-04','{"id": "inf-04", "category_id": "infantil", "name": "UD Ibiza", "group_name": "A"}'),
('teams','inf-05','{"id": "inf-05", "category_id": "infantil", "name": "SD Portmany A", "group_name": "A"}'),
('teams','inf-06','{"id": "inf-06", "category_id": "infantil", "name": "UD Collerense", "group_name": "B"}'),
('teams','inf-07','{"id": "inf-07", "category_id": "infantil", "name": "CE Constància", "group_name": "B"}'),
('teams','inf-08','{"id": "inf-08", "category_id": "infantil", "name": "Sherdor FC Academy U14", "group_name": "B"}'),
('teams','inf-09','{"id": "inf-09", "category_id": "infantil", "name": "SD Portmany Atlético", "group_name": "B"}'),
('teams','inf-10','{"id": "inf-10", "category_id": "infantil", "name": "UE Sant Josep", "group_name": "B"}'),
('teams','inf-11','{"id": "inf-11", "category_id": "infantil", "name": "SD Portmany B", "group_name": "B"}'),
('teams','u10-01','{"id": "u10-01", "category_id": "u10", "name": "Vitoria de Guimaraes", "group_name": "A"}'),
('teams','u10-02','{"id": "u10-02", "category_id": "u10", "name": "SCR Peña Deportiva A", "group_name": "A"}'),
('teams','u10-03','{"id": "u10-03", "category_id": "u10", "name": "SCR Peña Deportiva B", "group_name": "A"}'),
('teams','u10-04','{"id": "u10-04", "category_id": "u10", "name": "SD Portmany", "group_name": "A"}'),
('teams','u11-01','{"id": "u11-01", "category_id": "u11", "name": "FC Barcelona", "group_name": "A"}'),
('teams','u11-02','{"id": "u11-02", "category_id": "u11", "name": "CD Génova", "group_name": "A"}'),
('teams','u11-03','{"id": "u11-03", "category_id": "u11", "name": "CE Cide", "group_name": "A"}'),
('teams','u11-04','{"id": "u11-04", "category_id": "u11", "name": "CF Sant Rafel", "group_name": "A"}'),
('teams','u11-05','{"id": "u11-05", "category_id": "u11", "name": "UD Ibiza", "group_name": "A"}'),
('teams','u11-06','{"id": "u11-06", "category_id": "u11", "name": "CD Puig d''en Valls B", "group_name": "A"}'),
('teams','u11-07','{"id": "u11-07", "category_id": "u11", "name": "At. Baleares", "group_name": "B"}'),
('teams','u11-08','{"id": "u11-08", "category_id": "u11", "name": "Ultimate Madrid", "group_name": "B"}'),
('teams','u11-09','{"id": "u11-09", "category_id": "u11", "name": "CD Puig d''en Valls", "group_name": "B"}'),
('teams','u11-10','{"id": "u11-10", "category_id": "u11", "name": "SD Ibiza", "group_name": "B"}'),
('teams','u11-11','{"id": "u11-11", "category_id": "u11", "name": "SCR Peña Deportiva", "group_name": "B"}'),
('teams','u11-12','{"id": "u11-12", "category_id": "u11", "name": "SD Portmany", "group_name": "B"}'),
('teams','u12-01','{"id": "u12-01", "category_id": "u12", "name": "Elche CF", "group_name": "A"}'),
('teams','u12-02','{"id": "u12-02", "category_id": "u12", "name": "Club Calcio Oldenburg", "group_name": "A"}'),
('teams','u12-03','{"id": "u12-03", "category_id": "u12", "name": "UD Ibiza", "group_name": "A"}'),
('teams','u12-04','{"id": "u12-04", "category_id": "u12", "name": "SD Portmany", "group_name": "A"}'),
('teams','u12-05','{"id": "u12-05", "category_id": "u12", "name": "CD Guayarmina", "group_name": "B"}'),
('teams','u12-06','{"id": "u12-06", "category_id": "u12", "name": "Sherdor FC Academy", "group_name": "B"}'),
('teams','u12-07','{"id": "u12-07", "category_id": "u12", "name": "SD Ibiza", "group_name": "B"}'),
('teams','u12-08','{"id": "u12-08", "category_id": "u12", "name": "PE Sant Jordi", "group_name": "B"}'),
('teams','u12-09','{"id": "u12-09", "category_id": "u12", "name": "CF Sant Rafel", "group_name": "B"}'),
('teams','u9-01','{"id": "u9-01", "category_id": "u9", "name": "AD Col. San Pedro", "group_name": "A"}'),
('teams','u9-02','{"id": "u9-02", "category_id": "u9", "name": "UD Ibiza", "group_name": "A"}'),
('teams','u9-03','{"id": "u9-03", "category_id": "u9", "name": "SD Portmany", "group_name": "A"}'),
('teams','u9-04','{"id": "u9-04", "category_id": "u9", "name": "PE Sant Jordi", "group_name": "A"}'),
('teams','u9-05','{"id": "u9-05", "category_id": "u9", "name": "Club Calcio Oldenburg", "group_name": "A"}'),
('teams','u9-06','{"id": "u9-06", "category_id": "u9", "name": "A.D. Penya Independent", "group_name": "A"}'),
('venues','putxet','{"id": "putxet", "name": "Es Putxet", "maps_url": "https://www.google.com/maps/search/?api=1&query=Es+Putxet+Ibiza"}'),
('venues','josep','{"id": "josep", "name": "Sant Josep", "maps_url": "https://www.google.com/maps/search/?api=1&query=Sant+Josep+Ibiza"}'),
('venues','rafel','{"id": "rafel", "name": "Sant Rafel", "maps_url": "https://www.google.com/maps/search/?api=1&query=Sant+Rafel+Ibiza"}'),
('venues','canto','{"id": "canto", "name": "Can Cantó", "maps_url": "https://www.google.com/maps/search/?api=1&query=Can+Cantó+Ibiza"}'),
('venues','antoni','{"id": "antoni", "name": "Sant Antoni", "maps_url": "https://www.google.com/maps/search/?api=1&query=Sant+Antoni+Ibiza"}'),
('venues','kiko','{"id": "kiko", "name": "Kiko Serra", "maps_url": "https://www.google.com/maps/search/?api=1&query=Kiko+Serra+Ibiza"}'),
('pitches','putxet-0','{"id": "putxet-0", "venue_id": "putxet", "name": "Es Putxet · F11", "active": true, "formats": [11]}'),
('pitches','putxet-1','{"id": "putxet-1", "venue_id": "putxet", "name": "Es Putxet · 1", "active": true, "formats": [7, 8]}'),
('pitches','putxet-2','{"id": "putxet-2", "venue_id": "putxet", "name": "Es Putxet · 2", "active": true, "formats": [7, 8]}'),
('pitches','josep-0','{"id": "josep-0", "venue_id": "josep", "name": "Sant Josep · F11", "active": true, "formats": [11]}'),
('pitches','josep-1','{"id": "josep-1", "venue_id": "josep", "name": "Sant Josep · 1", "active": true, "formats": [7, 8]}'),
('pitches','josep-2','{"id": "josep-2", "venue_id": "josep", "name": "Sant Josep · 2", "active": true, "formats": [7, 8]}'),
('pitches','rafel-0','{"id": "rafel-0", "venue_id": "rafel", "name": "Sant Rafel · F11", "active": true, "formats": [11]}'),
('pitches','rafel-1','{"id": "rafel-1", "venue_id": "rafel", "name": "Sant Rafel · 1", "active": true, "formats": [7, 8]}'),
('pitches','rafel-2','{"id": "rafel-2", "venue_id": "rafel", "name": "Sant Rafel · 2", "active": true, "formats": [7, 8]}'),
('pitches','canto-0','{"id": "canto-0", "venue_id": "canto", "name": "Can Cantó · F11", "active": true, "formats": [11]}'),
('pitches','canto-1','{"id": "canto-1", "venue_id": "canto", "name": "Can Cantó · 1", "active": true, "formats": [7, 8]}'),
('pitches','canto-2','{"id": "canto-2", "venue_id": "canto", "name": "Can Cantó · 2", "active": true, "formats": [7, 8]}'),
('pitches','antoni-0','{"id": "antoni-0", "venue_id": "antoni", "name": "Sant Antoni · F11", "active": true, "formats": [11]}'),
('pitches','kiko-0','{"id": "kiko-0", "venue_id": "kiko", "name": "Kiko Serra · F11", "active": true, "formats": [11]}'),
('matches','cad-01-vs-cad-02','{"id": "cad-01-vs-cad-02", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-01", "away_team_id": "cad-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-01-vs-cad-03','{"id": "cad-01-vs-cad-03", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-01", "away_team_id": "cad-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-01-vs-cad-04','{"id": "cad-01-vs-cad-04", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-01", "away_team_id": "cad-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-01-vs-cad-05','{"id": "cad-01-vs-cad-05", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-01", "away_team_id": "cad-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-02-vs-cad-03','{"id": "cad-02-vs-cad-03", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-02", "away_team_id": "cad-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-02-vs-cad-04','{"id": "cad-02-vs-cad-04", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-02", "away_team_id": "cad-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-02-vs-cad-05','{"id": "cad-02-vs-cad-05", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-02", "away_team_id": "cad-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-03-vs-cad-04','{"id": "cad-03-vs-cad-04", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-03", "away_team_id": "cad-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-03-vs-cad-05','{"id": "cad-03-vs-cad-05", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-03", "away_team_id": "cad-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-04-vs-cad-05','{"id": "cad-04-vs-cad-05", "category_id": "cadete", "phase": "group", "group_name": "A", "home_team_id": "cad-04", "away_team_id": "cad-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-06-vs-cad-07','{"id": "cad-06-vs-cad-07", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-06", "away_team_id": "cad-07", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-06-vs-cad-08','{"id": "cad-06-vs-cad-08", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-06", "away_team_id": "cad-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-06-vs-cad-09','{"id": "cad-06-vs-cad-09", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-06", "away_team_id": "cad-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-07-vs-cad-08','{"id": "cad-07-vs-cad-08", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-07", "away_team_id": "cad-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-07-vs-cad-09','{"id": "cad-07-vs-cad-09", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-07", "away_team_id": "cad-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-08-vs-cad-09','{"id": "cad-08-vs-cad-09", "category_id": "cadete", "phase": "group", "group_name": "B", "home_team_id": "cad-08", "away_team_id": "cad-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-c1','{"id": "cad-c1", "category_id": "cadete", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "3A", "away_source": "3B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-c2','{"id": "cad-c2", "category_id": "cadete", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "4A", "away_source": "4B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-c3','{"id": "cad-c3", "category_id": "cadete", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "5A", "away_source": "3B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cad-c4','{"id": "cad-c4", "category_id": "cadete", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "5A", "away_source": "4B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cadete-final','{"id": "cadete-final", "category_id": "cadete", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "W:cadete-sf1", "away_source": "W:cadete-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cadete-sf1','{"id": "cadete-sf1", "category_id": "cadete", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "2B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cadete-sf2','{"id": "cadete-sf2", "category_id": "cadete", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "2A", "away_source": "1B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','cadete-third','{"id": "cadete-third", "category_id": "cadete", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "L:cadete-sf1", "away_source": "L:cadete-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-01-vs-inf-02','{"id": "inf-01-vs-inf-02", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-01", "away_team_id": "inf-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-01-vs-inf-03','{"id": "inf-01-vs-inf-03", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-01", "away_team_id": "inf-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-01-vs-inf-04','{"id": "inf-01-vs-inf-04", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-01", "away_team_id": "inf-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-01-vs-inf-05','{"id": "inf-01-vs-inf-05", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-01", "away_team_id": "inf-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-02-vs-inf-03','{"id": "inf-02-vs-inf-03", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-02", "away_team_id": "inf-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-02-vs-inf-04','{"id": "inf-02-vs-inf-04", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-02", "away_team_id": "inf-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-02-vs-inf-05','{"id": "inf-02-vs-inf-05", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-02", "away_team_id": "inf-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-03-vs-inf-04','{"id": "inf-03-vs-inf-04", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-03", "away_team_id": "inf-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-03-vs-inf-05','{"id": "inf-03-vs-inf-05", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-03", "away_team_id": "inf-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-04-vs-inf-05','{"id": "inf-04-vs-inf-05", "category_id": "infantil", "phase": "group", "group_name": "A", "home_team_id": "inf-04", "away_team_id": "inf-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-06-vs-inf-07','{"id": "inf-06-vs-inf-07", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-06", "away_team_id": "inf-07", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-06-vs-inf-08','{"id": "inf-06-vs-inf-08", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-06", "away_team_id": "inf-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-06-vs-inf-09','{"id": "inf-06-vs-inf-09", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-06", "away_team_id": "inf-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-06-vs-inf-10','{"id": "inf-06-vs-inf-10", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-06", "away_team_id": "inf-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-06-vs-inf-11','{"id": "inf-06-vs-inf-11", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-06", "away_team_id": "inf-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-07-vs-inf-08','{"id": "inf-07-vs-inf-08", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-07", "away_team_id": "inf-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-07-vs-inf-09','{"id": "inf-07-vs-inf-09", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-07", "away_team_id": "inf-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-07-vs-inf-10','{"id": "inf-07-vs-inf-10", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-07", "away_team_id": "inf-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-07-vs-inf-11','{"id": "inf-07-vs-inf-11", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-07", "away_team_id": "inf-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-08-vs-inf-09','{"id": "inf-08-vs-inf-09", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-08", "away_team_id": "inf-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-08-vs-inf-10','{"id": "inf-08-vs-inf-10", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-08", "away_team_id": "inf-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-08-vs-inf-11','{"id": "inf-08-vs-inf-11", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-08", "away_team_id": "inf-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-09-vs-inf-10','{"id": "inf-09-vs-inf-10", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-09", "away_team_id": "inf-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-09-vs-inf-11','{"id": "inf-09-vs-inf-11", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-09", "away_team_id": "inf-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-10-vs-inf-11','{"id": "inf-10-vs-inf-11", "category_id": "infantil", "phase": "group", "group_name": "B", "home_team_id": "inf-10", "away_team_id": "inf-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-c1','{"id": "inf-c1", "category_id": "infantil", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "3A", "away_source": "3B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','inf-c2','{"id": "inf-c2", "category_id": "infantil", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "4A", "away_source": "5A", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','infantil-final','{"id": "infantil-final", "category_id": "infantil", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "W:infantil-sf1", "away_source": "W:infantil-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','infantil-sf1','{"id": "infantil-sf1", "category_id": "infantil", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "2B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','infantil-sf2','{"id": "infantil-sf2", "category_id": "infantil", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "2A", "away_source": "1B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','infantil-third','{"id": "infantil-third", "category_id": "infantil", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "L:infantil-sf1", "away_source": "L:infantil-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-01-vs-u10-02','{"id": "u10-01-vs-u10-02", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-01", "away_team_id": "u10-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-01-vs-u10-03','{"id": "u10-01-vs-u10-03", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-01", "away_team_id": "u10-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-01-vs-u10-04','{"id": "u10-01-vs-u10-04", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-01", "away_team_id": "u10-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-02-vs-u10-01','{"id": "u10-02-vs-u10-01", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-02", "away_team_id": "u10-01", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-02-vs-u10-03','{"id": "u10-02-vs-u10-03", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-02", "away_team_id": "u10-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-02-vs-u10-04','{"id": "u10-02-vs-u10-04", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-02", "away_team_id": "u10-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-03-vs-u10-01','{"id": "u10-03-vs-u10-01", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-03", "away_team_id": "u10-01", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-03-vs-u10-02','{"id": "u10-03-vs-u10-02", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-03", "away_team_id": "u10-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-03-vs-u10-04','{"id": "u10-03-vs-u10-04", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-03", "away_team_id": "u10-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-04-vs-u10-01','{"id": "u10-04-vs-u10-01", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-04", "away_team_id": "u10-01", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-04-vs-u10-02','{"id": "u10-04-vs-u10-02", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-04", "away_team_id": "u10-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-04-vs-u10-03','{"id": "u10-04-vs-u10-03", "category_id": "u10", "phase": "group", "group_name": "A", "home_team_id": "u10-04", "away_team_id": "u10-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-final','{"id": "u10-final", "category_id": "u10", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "2A", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u10-third','{"id": "u10-third", "category_id": "u10", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "3A", "away_source": "4A", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-01-vs-u11-02','{"id": "u11-01-vs-u11-02", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-01", "away_team_id": "u11-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-01-vs-u11-03','{"id": "u11-01-vs-u11-03", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-01", "away_team_id": "u11-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-01-vs-u11-04','{"id": "u11-01-vs-u11-04", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-01", "away_team_id": "u11-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-01-vs-u11-05','{"id": "u11-01-vs-u11-05", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-01", "away_team_id": "u11-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-01-vs-u11-06','{"id": "u11-01-vs-u11-06", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-01", "away_team_id": "u11-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-02-vs-u11-03','{"id": "u11-02-vs-u11-03", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-02", "away_team_id": "u11-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-02-vs-u11-04','{"id": "u11-02-vs-u11-04", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-02", "away_team_id": "u11-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-02-vs-u11-05','{"id": "u11-02-vs-u11-05", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-02", "away_team_id": "u11-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-02-vs-u11-06','{"id": "u11-02-vs-u11-06", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-02", "away_team_id": "u11-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-03-vs-u11-04','{"id": "u11-03-vs-u11-04", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-03", "away_team_id": "u11-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-03-vs-u11-05','{"id": "u11-03-vs-u11-05", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-03", "away_team_id": "u11-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-03-vs-u11-06','{"id": "u11-03-vs-u11-06", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-03", "away_team_id": "u11-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-04-vs-u11-05','{"id": "u11-04-vs-u11-05", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-04", "away_team_id": "u11-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-04-vs-u11-06','{"id": "u11-04-vs-u11-06", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-04", "away_team_id": "u11-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-05-vs-u11-06','{"id": "u11-05-vs-u11-06", "category_id": "u11", "phase": "group", "group_name": "A", "home_team_id": "u11-05", "away_team_id": "u11-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-07-vs-u11-08','{"id": "u11-07-vs-u11-08", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-07", "away_team_id": "u11-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-07-vs-u11-09','{"id": "u11-07-vs-u11-09", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-07", "away_team_id": "u11-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-07-vs-u11-10','{"id": "u11-07-vs-u11-10", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-07", "away_team_id": "u11-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-07-vs-u11-11','{"id": "u11-07-vs-u11-11", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-07", "away_team_id": "u11-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-07-vs-u11-12','{"id": "u11-07-vs-u11-12", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-07", "away_team_id": "u11-12", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-08-vs-u11-09','{"id": "u11-08-vs-u11-09", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-08", "away_team_id": "u11-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-08-vs-u11-10','{"id": "u11-08-vs-u11-10", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-08", "away_team_id": "u11-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-08-vs-u11-11','{"id": "u11-08-vs-u11-11", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-08", "away_team_id": "u11-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-08-vs-u11-12','{"id": "u11-08-vs-u11-12", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-08", "away_team_id": "u11-12", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-09-vs-u11-10','{"id": "u11-09-vs-u11-10", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-09", "away_team_id": "u11-10", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-09-vs-u11-11','{"id": "u11-09-vs-u11-11", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-09", "away_team_id": "u11-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-09-vs-u11-12','{"id": "u11-09-vs-u11-12", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-09", "away_team_id": "u11-12", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-10-vs-u11-11','{"id": "u11-10-vs-u11-11", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-10", "away_team_id": "u11-11", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-10-vs-u11-12','{"id": "u11-10-vs-u11-12", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-10", "away_team_id": "u11-12", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-11-vs-u11-12','{"id": "u11-11-vs-u11-12", "category_id": "u11", "phase": "group", "group_name": "B", "home_team_id": "u11-11", "away_team_id": "u11-12", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-final','{"id": "u11-final", "category_id": "u11", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "W:u11-sf1", "away_source": "W:u11-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-sf1','{"id": "u11-sf1", "category_id": "u11", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "2B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-sf2','{"id": "u11-sf2", "category_id": "u11", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "2A", "away_source": "1B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u11-third','{"id": "u11-third", "category_id": "u11", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "L:u11-sf1", "away_source": "L:u11-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-01-vs-u12-02','{"id": "u12-01-vs-u12-02", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-01", "away_team_id": "u12-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-01-vs-u12-03','{"id": "u12-01-vs-u12-03", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-01", "away_team_id": "u12-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-01-vs-u12-04','{"id": "u12-01-vs-u12-04", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-01", "away_team_id": "u12-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-02-vs-u12-03','{"id": "u12-02-vs-u12-03", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-02", "away_team_id": "u12-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-02-vs-u12-04','{"id": "u12-02-vs-u12-04", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-02", "away_team_id": "u12-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-03-vs-u12-04','{"id": "u12-03-vs-u12-04", "category_id": "u12", "phase": "group", "group_name": "A", "home_team_id": "u12-03", "away_team_id": "u12-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-05-vs-u12-06','{"id": "u12-05-vs-u12-06", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-05", "away_team_id": "u12-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-05-vs-u12-07','{"id": "u12-05-vs-u12-07", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-05", "away_team_id": "u12-07", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-05-vs-u12-08','{"id": "u12-05-vs-u12-08", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-05", "away_team_id": "u12-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-05-vs-u12-09','{"id": "u12-05-vs-u12-09", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-05", "away_team_id": "u12-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-06-vs-u12-07','{"id": "u12-06-vs-u12-07", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-06", "away_team_id": "u12-07", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-06-vs-u12-08','{"id": "u12-06-vs-u12-08", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-06", "away_team_id": "u12-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-06-vs-u12-09','{"id": "u12-06-vs-u12-09", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-06", "away_team_id": "u12-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-07-vs-u12-08','{"id": "u12-07-vs-u12-08", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-07", "away_team_id": "u12-08", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-07-vs-u12-09','{"id": "u12-07-vs-u12-09", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-07", "away_team_id": "u12-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-08-vs-u12-09','{"id": "u12-08-vs-u12-09", "category_id": "u12", "phase": "group", "group_name": "B", "home_team_id": "u12-08", "away_team_id": "u12-09", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-c1','{"id": "u12-c1", "category_id": "u12", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "3A", "away_source": "3B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-c2','{"id": "u12-c2", "category_id": "u12", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "4A", "away_source": "4B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-c3','{"id": "u12-c3", "category_id": "u12", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "3A", "away_source": "5B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-c4','{"id": "u12-c4", "category_id": "u12", "phase": "consolation", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "4A", "away_source": "5B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-final','{"id": "u12-final", "category_id": "u12", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "W:u12-sf1", "away_source": "W:u12-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-sf1','{"id": "u12-sf1", "category_id": "u12", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "2B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-sf2','{"id": "u12-sf2", "category_id": "u12", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "2A", "away_source": "1B", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u12-third','{"id": "u12-third", "category_id": "u12", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "L:u12-sf1", "away_source": "L:u12-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-01-vs-u9-02','{"id": "u9-01-vs-u9-02", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-01", "away_team_id": "u9-02", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-01-vs-u9-03','{"id": "u9-01-vs-u9-03", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-01", "away_team_id": "u9-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-01-vs-u9-04','{"id": "u9-01-vs-u9-04", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-01", "away_team_id": "u9-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-01-vs-u9-05','{"id": "u9-01-vs-u9-05", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-01", "away_team_id": "u9-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-01-vs-u9-06','{"id": "u9-01-vs-u9-06", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-01", "away_team_id": "u9-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-02-vs-u9-03','{"id": "u9-02-vs-u9-03", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-02", "away_team_id": "u9-03", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-02-vs-u9-04','{"id": "u9-02-vs-u9-04", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-02", "away_team_id": "u9-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-02-vs-u9-05','{"id": "u9-02-vs-u9-05", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-02", "away_team_id": "u9-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-02-vs-u9-06','{"id": "u9-02-vs-u9-06", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-02", "away_team_id": "u9-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-03-vs-u9-04','{"id": "u9-03-vs-u9-04", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-03", "away_team_id": "u9-04", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-03-vs-u9-05','{"id": "u9-03-vs-u9-05", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-03", "away_team_id": "u9-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-03-vs-u9-06','{"id": "u9-03-vs-u9-06", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-03", "away_team_id": "u9-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-04-vs-u9-05','{"id": "u9-04-vs-u9-05", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-04", "away_team_id": "u9-05", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-04-vs-u9-06','{"id": "u9-04-vs-u9-06", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-04", "away_team_id": "u9-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-05-vs-u9-06','{"id": "u9-05-vs-u9-06", "category_id": "u9", "phase": "group", "group_name": "A", "home_team_id": "u9-05", "away_team_id": "u9-06", "home_source": null, "away_source": null, "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-final','{"id": "u9-final", "category_id": "u9", "phase": "final", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "W:u9-sf1", "away_source": "W:u9-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-sf1','{"id": "u9-sf1", "category_id": "u9", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "1A", "away_source": "4A", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-sf2','{"id": "u9-sf2", "category_id": "u9", "phase": "semifinal", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "2A", "away_source": "3A", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}'),
('matches','u9-third','{"id": "u9-third", "category_id": "u9", "phase": "third_place", "group_name": null, "home_team_id": null, "away_team_id": null, "home_source": "L:u9-sf1", "away_source": "L:u9-sf2", "kickoff_at": null, "venue": null, "pitch_id": null, "status": "scheduled", "updated_at": "2026-12-02T00:00:00Z", "home_score": null, "away_score": null, "home_penalties": null, "away_penalties": null, "scoring_mode": "manual"}');
insert into public.venues (id,name,address,maps_url) values
('canto','Can Cantó','Carrer des Cubells 12, Eivissa','https://www.google.com/maps/search/?api=1&query=Can+Cant%C3%B3+Eivissa');
insert into public.pitches (id,venue_id,name,active,formats) values
('putxet-0','putxet','Es Putxet · F11',true,array[11]),
('josep-0','josep','Sant Josep · F11',true,array[11]),
('rafel-0','rafel','Sant Rafel · F11',true,array[11]),
('canto-0','canto','Can Cantó · F11',true,array[11]),
('canto-1','canto','Can Cantó · 1',true,array[7,8]),
('canto-2','canto','Can Cantó · 2',true,array[7,8]);

do $guard$
begin
  if exists (
    select 1 from trofeu_private.catalog c left join public.matches m using(id)
    where c.kind='matches' and (m.id is null or
      (m.category_id,m.phase,m.group_name,m.home_team_id,m.away_team_id,m.home_source,m.away_source)
      is distinct from (c.payload::jsonb->>'category_id',c.payload::jsonb->>'phase',
        c.payload::jsonb->>'group_name',c.payload::jsonb->>'home_team_id',
        c.payload::jsonb->>'away_team_id',c.payload::jsonb->>'home_source',c.payload::jsonb->>'away_source'))
  ) or (select count(*) from public.teams)<>51 or exists (
    select 1 from trofeu_private.catalog c left join public.teams t using(id)
    where c.kind='teams' and (t.id is null or (t.name,t.category_id,t.group_name) is distinct from
      (c.payload::jsonb->>'name',c.payload::jsonb->>'category_id',c.payload::jsonb->>'group_name'))
  ) then
    raise exception 'Cambió el inventario de equipos o partidos. Revisa antes de integrar.';
  end if;
end $guard$;



set local lock_timeout='8s';
create table trofeu_private.match_audit (
    id bigint generated always as identity primary key,
    recorded_at timestamptz not null default clock_timestamp(),
    actor uuid,
    database_user name not null,
    match_id text not null,
    operation text not null check (operation in ('INSERT','UPDATE','DELETE')),
    before_state jsonb,
    after_state jsonb
);
create index match_audit_match_id on trofeu_private.match_audit(match_id,id);
alter table trofeu_private.match_audit enable row level security;
revoke all on trofeu_private.match_audit from public,anon,authenticated,trofeu_worker;
create function trofeu_private.record_match_change() returns trigger
language plpgsql security definer set search_path='' as $audit$
begin
    insert into trofeu_private.match_audit(actor,database_user,match_id,operation,before_state,after_state)
    values (auth.uid(),session_user,coalesce(new.id,old.id),tg_op,
            case when tg_op<>'INSERT' then pg_catalog.to_jsonb(old) end,
            case when tg_op<>'DELETE' then pg_catalog.to_jsonb(new) end);
    return null;
end
$audit$;
revoke all on function trofeu_private.record_match_change() from public,anon,authenticated,trofeu_worker;
create trigger tournament_match_audit
after insert or update or delete on public.matches
for each row execute function trofeu_private.record_match_change();

-- The application can clear the undo payload of a consumed action.
-- It needs no rights to edit the author, action or timestamp.
revoke update,delete on trofeu_private.history from trofeu_worker;
grant update(undo_state) on trofeu_private.history to trofeu_worker;


create role trofeu_preprod nologin;
grant trofeu_worker to trofeu_preprod;
create table trofeu_private.preprod_identity(
    id integer primary key check(id=1),
    project_ref text not null check(project_ref <> 'jhuxoubelvwdeipqahry')
);
revoke all on trofeu_private.preprod_identity from public,anon,authenticated;
grant select on trofeu_private.preprod_identity to trofeu_worker;
insert into trofeu_private.preprod_identity values(1,'abcdefghijklmnopqrst');
update public.teams set name='Equipo de ensayo ' || upper(id),crest_url=null,photo_url=null;
update trofeu_private.catalog
   set payload=(payload::jsonb || jsonb_build_object('name','Equipo de ensayo ' || upper(id),
                                                   'crest_url',null,'photo_url',null))::text
 where kind='teams';
commit;
