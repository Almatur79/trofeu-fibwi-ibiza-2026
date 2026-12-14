BEGIN;
DO $rollback$
DECLARE a record;
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
   RAISE EXCEPTION 'Proyecto incorrecto';
 END IF;
 IF EXISTS(SELECT 1 FROM trofeu_reversion_api.acl_actual WHERE
    NOT (tipo='FUNCTION' AND objeto LIKE 'public.import_roster(%' AND destinatario='authenticated'
         AND privilege_type='EXECUTE' AND NOT is_grantable)) THEN
   RAISE EXCEPTION 'Las ACL cambiaron tras el cierre; coteja antes de revertir';
 END IF;
 REVOKE EXECUTE ON FUNCTION public.import_roster(text,text,jsonb,jsonb) FROM authenticated;
 FOR a IN SELECT * FROM trofeu_reversion_api.acl_original ORDER BY (columna IS NOT NULL) LOOP
   EXECUTE format('GRANT %s%s ON %s %s TO %s%s',a.privilege_type,
     CASE WHEN a.columna IS NULL THEN '' ELSE format(' (%I)',a.columna) END,
     a.tipo,a.objeto,a.destinatario,CASE WHEN a.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END);
 END LOOP;
 IF EXISTS((SELECT * FROM trofeu_reversion_api.acl_actual EXCEPT SELECT * FROM trofeu_reversion_api.acl_original)
    UNION ALL (SELECT * FROM trofeu_reversion_api.acl_original EXCEPT SELECT * FROM trofeu_reversion_api.acl_actual)) THEN
   RAISE EXCEPTION 'Las ACL restauradas no coinciden';
 END IF;
END
$rollback$;
COMMIT;
