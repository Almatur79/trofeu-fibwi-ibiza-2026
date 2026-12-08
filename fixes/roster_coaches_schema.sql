-- Proposed schema; not yet applied. Review grants and test in preproduction.
BEGIN;
CREATE TABLE public.coaches (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 team_id text NOT NULL REFERENCES public.teams(id),
 full_name text NOT NULL CHECK (length(btrim(full_name)) BETWEEN 1 AND 150),
 role text NOT NULL CHECK (length(btrim(role)) BETWEEN 1 AND 80),
 published boolean NOT NULL DEFAULT false
);
CREATE UNIQUE INDEX coaches_identity ON public.coaches(team_id,lower(btrim(full_name)),lower(btrim(role)));
ALTER TABLE public.coaches ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.coaches FROM PUBLIC,anon,authenticated;
GRANT SELECT,INSERT ON public.coaches TO authenticated;
CREATE POLICY coaches_admin_read ON public.coaches FOR SELECT TO authenticated USING (EXISTS (SELECT 1 FROM public.user_roles WHERE user_id=(SELECT auth.uid()) AND role='superadmin'));
CREATE POLICY coaches_admin_insert ON public.coaches FOR INSERT TO authenticated WITH CHECK (NOT published AND EXISTS (SELECT 1 FROM public.user_roles WHERE user_id=(SELECT auth.uid()) AND role='superadmin'));
CREATE TABLE public.roster_import_audit (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 team_id text NOT NULL REFERENCES public.teams(id),
 actor_id uuid NOT NULL DEFAULT auth.uid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 players_inserted integer NOT NULL CHECK(players_inserted>=0),
 coaches_inserted integer NOT NULL CHECK(coaches_inserted>=0)
);
ALTER TABLE public.roster_import_audit ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.roster_import_audit FROM PUBLIC,anon,authenticated;
-- No client grants until atomic import and trusted audit mechanism are implemented.
COMMIT;
