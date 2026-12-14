-- Ejecutar después de revertir el calendario y conciliar toda la actividad posterior.
BEGIN;
DO $restore$
DECLARE f record; p record; a record;
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
 IF EXISTS (SELECT 1 FROM public.players) OR EXISTS(SELECT 1 FROM public.coaches)
    OR EXISTS (SELECT 1 FROM trofeu_private.players) THEN
   RAISE EXCEPTION 'Existen plantillas. Conciliar antes de revertir';
 END IF;
 FOR f IN SELECT * FROM trofeu_reversion_correcciones.funciones LOOP
   IF (SELECT proowner FROM pg_proc WHERE oid=to_regprocedure(f.firma)) IS DISTINCT FROM f.propietario THEN
      RAISE EXCEPTION 'El propietario de la función cambió desde la captura';
   END IF;
   EXECUTE f.definicion;
 END LOOP;
 REVOKE ALL ON FUNCTION public.import_roster(text,text,jsonb,jsonb) FROM PUBLIC, anon, authenticated;
 SELECT * INTO STRICT f FROM trofeu_reversion_correcciones.funciones WHERE firma LIKE '%import_roster(%';
 FOR a IN SELECT * FROM aclexplode(coalesce(f.acl,acldefault('f',f.propietario)))
          WHERE grantee=0 OR pg_get_userbyid(grantee) IN ('anon','authenticated') LOOP
   EXECUTE format('GRANT %s ON FUNCTION public.import_roster(text,text,jsonb,jsonb) TO %s%s',
        a.privilege_type,CASE WHEN a.grantee=0 THEN 'PUBLIC' ELSE quote_ident(pg_get_userbyid(a.grantee)) END,
        CASE WHEN a.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END);
 END LOOP;
 FOR p IN SELECT r.*,c.relowner FROM trofeu_reversion_correcciones.permisos r JOIN pg_class c ON c.oid=to_regclass(r.tabla) LOOP
   EXECUTE format('REVOKE ALL ON TABLE %s FROM PUBLIC, anon, authenticated',to_regclass(p.tabla));
   FOR a IN SELECT * FROM aclexplode(coalesce(p.acl,acldefault('r',p.relowner)))
            WHERE grantee=0 OR pg_get_userbyid(grantee) IN ('anon','authenticated') LOOP
     EXECUTE format('GRANT %s ON TABLE %s TO %s%s',a.privilege_type,to_regclass(p.tabla),
        CASE WHEN a.grantee=0 THEN 'PUBLIC' ELSE quote_ident(pg_get_userbyid(a.grantee)) END,
        CASE WHEN a.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END);
   END LOOP;
 END LOOP;
END
$restore$;
COMMIT;
