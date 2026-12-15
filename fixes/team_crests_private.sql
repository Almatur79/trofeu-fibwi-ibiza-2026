BEGIN;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
  RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
 END IF;
END
$guard$;
CREATE TABLE trofeu_private.team_crests (
 team_id text PRIMARY KEY REFERENCES public.teams(id),
 image text NOT NULL CHECK (length(image)<=70000 AND image ~ '^data:image/webp;base64,[A-Za-z0-9+/=]+$'),
 revision uuid NOT NULL DEFAULT gen_random_uuid()
);
ALTER TABLE trofeu_private.team_crests ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON trofeu_private.team_crests FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON trofeu_private.team_crests TO trofeu_worker;
CREATE POLICY worker_crest_read ON trofeu_private.team_crests FOR SELECT TO trofeu_worker USING (true);
CREATE POLICY worker_crest_insert ON trofeu_private.team_crests FOR INSERT TO trofeu_worker
 WITH CHECK (EXISTS (SELECT FROM public.user_roles WHERE user_id=(SELECT auth.uid()) AND role='superadmin'));
CREATE POLICY worker_crest_update ON trofeu_private.team_crests FOR UPDATE TO trofeu_worker
 USING (EXISTS (SELECT FROM public.user_roles WHERE user_id=(SELECT auth.uid()) AND role='superadmin'))
 WITH CHECK (EXISTS (SELECT FROM public.user_roles WHERE user_id=(SELECT auth.uid()) AND role='superadmin'));
COMMIT;
