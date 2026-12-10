BEGIN;
CREATE TABLE IF NOT EXISTS public.team_kits (
 team_id text PRIMARY KEY REFERENCES public.teams(id) ON DELETE CASCADE,
 home_kit_url text,
 away_kit_url text,
 updated_at timestamptz NOT NULL DEFAULT now(),
 CONSTRAINT home_kit_format CHECK (home_kit_url IS NULL OR (length(home_kit_url)<=180000 AND home_kit_url ~ '^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$')),
 CONSTRAINT away_kit_format CHECK (away_kit_url IS NULL OR (length(away_kit_url)<=180000 AND away_kit_url ~ '^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$'))
);
ALTER TABLE public.team_kits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.team_kits FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.team_kits TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.team_kits TO trofeu_worker;
DROP POLICY IF EXISTS kits_read ON public.team_kits;
CREATE POLICY kits_read ON public.team_kits FOR SELECT TO authenticated,trofeu_worker USING (true);
DROP POLICY IF EXISTS kits_worker_write ON public.team_kits;
CREATE POLICY kits_worker_write ON public.team_kits FOR ALL TO trofeu_worker USING (true) WITH CHECK (true);
COMMIT;
