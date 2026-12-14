BEGIN;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
END
$guard$;
CREATE SCHEMA trofeu_reversion_api;
REVOKE ALL ON SCHEMA trofeu_reversion_api FROM PUBLIC, anon, authenticated, trofeu_worker;
CREATE VIEW trofeu_reversion_api.acl_actual AS
WITH perms AS (
  SELECT CASE WHEN c.relkind='S' THEN 'SEQUENCE' ELSE 'TABLE' END AS tipo,
   format('%I.%I',n.nspname,c.relname) AS objeto, NULL::text AS columna, a.*
  FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  CROSS JOIN LATERAL aclexplode(coalesce(c.relacl,acldefault(CASE WHEN c.relkind='S' THEN 'S'::"char" ELSE 'r'::"char" END,c.relowner))) a
  WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S')
  UNION ALL
  SELECT 'TABLE',format('%I.%I',n.nspname,c.relname),b.attname,a.*
  FROM pg_attribute b JOIN pg_class c ON c.oid=b.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace
  CROSS JOIN LATERAL aclexplode(b.attacl) a
  WHERE n.nspname='public' AND b.attnum>0 AND NOT b.attisdropped
  UNION ALL
  SELECT CASE WHEN p.prokind='p' THEN 'PROCEDURE' ELSE 'FUNCTION' END,
   format('%I.%I(%s)',n.nspname,p.proname,pg_get_function_identity_arguments(p.oid)),NULL::text,a.*
  FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
  CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
  WHERE n.nspname='public'
)
SELECT tipo,objeto,columna,pg_get_userbyid(grantor) AS otorgante,
 CASE WHEN grantee=0 THEN 'PUBLIC' ELSE quote_ident(pg_get_userbyid(grantee)) END AS destinatario,
 privilege_type,is_grantable
FROM perms WHERE grantee=0 OR pg_get_userbyid(grantee) IN ('anon','authenticated');
CREATE TABLE trofeu_reversion_api.acl_original AS TABLE trofeu_reversion_api.acl_actual;

DO $apply$
DECLARE a record;
BEGIN
 IF EXISTS(SELECT 1 FROM trofeu_reversion_api.acl_original WHERE otorgante<>current_user) THEN
   RAISE EXCEPTION 'ACL de otro otorgante requieren revisión';
 END IF;
 FOR a IN SELECT DISTINCT objeto,columna,destinatario FROM trofeu_reversion_api.acl_original WHERE columna IS NOT NULL LOOP
   EXECUTE format('REVOKE ALL (%I) ON TABLE %s FROM %s',a.columna,a.objeto,a.destinatario);
 END LOOP;
END
$apply$;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon, authenticated;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC, anon, authenticated;
REVOKE ALL ON ALL ROUTINES IN SCHEMA public FROM PUBLIC, anon, authenticated;
-- El servidor llama a esta RPC con el JWT del usuario y la función exige superadmin.
GRANT EXECUTE ON FUNCTION public.import_roster(text,text,jsonb,jsonb) TO authenticated;
DO $verify$
BEGIN
 IF EXISTS(SELECT 1 FROM trofeu_reversion_api.acl_actual WHERE
     NOT (tipo='FUNCTION' AND objeto LIKE 'public.import_roster(%' AND destinatario='authenticated'
          AND privilege_type='EXECUTE' AND NOT is_grantable)) THEN
     RAISE EXCEPTION 'Quedan permisos directos no previstos';
 END IF;
 IF NOT has_table_privilege('trofeu_preprod','public.matches','SELECT')
   OR NOT has_table_privilege('trofeu_preprod','public.user_roles','SELECT')
   OR NOT has_table_privilege('trofeu_preprod','public.match_events','INSERT') THEN
   RAISE EXCEPTION 'Permisos de Render incompletos';
 END IF;
END
$verify$;
COMMIT;
