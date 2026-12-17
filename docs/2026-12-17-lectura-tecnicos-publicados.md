# Lectura de técnicos publicados en preproducción — 17/12/2026

Autorización específica de la organización: conceder únicamente lectura de técnicos publicados al servicio de preproducción. Sin producción, sin cambio de cuentas, sin escritura de técnicos, sin lanzamiento público. Render activo: dep-dci0r3s9v7es73a6tsq0 (043bcde905d50bd5d3fbe596c0c594a22c63176e); no se requiere desplegar la aplicación.

## Migración aplicada
Nombre: `trofeu_preprod_lectura_tecnicos_publicados`
```sql
-- Trofeu 2026: only private preproduction, read published staff.
DO $guard$
BEGIN
 IF current_user <> 'postgres' OR (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN RAISE EXCEPTION 'Preproducción privada requerida'; END IF;
 IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid='public.coaches'::regclass) THEN RAISE EXCEPTION 'RLS debe estar activa'; END IF;
 IF (SELECT rolbypassrls OR rolsuper FROM pg_roles WHERE rolname='trofeu_preprod') IS DISTINCT FROM false THEN RAISE EXCEPTION 'Rol privado no apto'; END IF;
 IF has_table_privilege('trofeu_preprod','public.coaches','SELECT,INSERT,UPDATE,DELETE') OR has_table_privilege('anon','public.coaches','SELECT') OR EXISTS(SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='coaches' AND policyname='trofeu_preprod_coaches_published_select') THEN RAISE EXCEPTION 'Permisos iniciales inesperados'; END IF;
END $guard$;
CREATE POLICY trofeu_preprod_coaches_published_select ON public.coaches FOR SELECT TO trofeu_preprod USING (published IS TRUE);
GRANT SELECT ON TABLE public.coaches TO trofeu_preprod;

```

## Verificación alojada

- RLS continúa activa en `public.coaches`. Solo el rol de conexión `trofeu_preprod` tiene el nuevo SELECT con predicado `published IS TRUE`, sin INSERT, UPDATE, DELETE ni TRUNCATE; no se amplió el acceso de anon, authenticated ni trofeu_worker. Sin cambios en los roles de las 12 cuentas.
- Cotejo posterior: 53 equipos, 145 partidos, 209 jugadores publicados y 48 técnicos publicados en 16 equipos; huellas del calendario, equipos y roles idénticas a las anteriores. Cero registros ficticios persistentes.
- Comprobación HTTPS real con sesión de invitación existente en navegador de escritorio: ficha AD Colegio San Pedro, Benjamín Sub-9, pestaña Plantilla: 10 jugadores y 2 técnicos, sin error. Se verifican recuentos, no se adjuntan nombres ni capturas con datos personales.
- No se ejecutó prueba física en iPhone. La prueba de negación mediante SET ROLE desde el conector de mantenimiento no pudo completarse (la base deniega SET ROLE); la sentencia se revirtió y se verificó la ausencia del registro ficticio. El predicado y privilegios se verificaron por catálogo. Los accesos de superadministración siguen pendientes de revisión.
- El lote de plantillas se cargó mediante la conexión administrativa autorizada con auditoría privada (revisiones 22 y 23), sin datos de menores en este repositorio.

## Reversión exclusiva del permiso

Solo previa autorización y tras confirmar que sigue siendo el mismo proyecto y la política coincide. No borra plantillas ni altera sus flags de publicación.
```sql
BEGIN;
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN RAISE EXCEPTION 'Preproducción privada requerida'; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='coaches' AND policyname='trofeu_preprod_coaches_published_select' AND cmd='SELECT' AND roles=ARRAY['trofeu_preprod']::name[] AND qual='(published IS TRUE)') THEN RAISE EXCEPTION 'Política modificada'; END IF;
END $guard$;
REVOKE SELECT ON TABLE public.coaches FROM trofeu_preprod;
DROP POLICY trofeu_preprod_coaches_published_select ON public.coaches;
COMMIT;
```
