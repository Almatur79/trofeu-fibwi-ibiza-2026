-- Ejecutar solo si el despliegue añadió ambas pistas y el catálogo anterior tenía Kiko F11 activo.
BEGIN;
DO $kiko$
BEGIN
    IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1)
        IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
        RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
    END IF;
    LOCK TABLE public.matches, public.field_assignments, public.pitches IN SHARE ROW EXCLUSIVE MODE;
    IF EXISTS (SELECT 1 FROM public.matches WHERE pitch_id IN ('kiko1','kiko2'))
       OR EXISTS (SELECT 1 FROM public.field_assignments WHERE pitch_id IN ('kiko1','kiko2'))
       OR EXISTS (SELECT 1 FROM trofeu_private.incidents WHERE pitch IN ('kiko-1','kiko-2')) THEN
        RAISE EXCEPTION 'Las pistas tienen referencias. Reconciliar antes de revertir';
    END IF;
    DELETE FROM public.pitches WHERE id IN ('kiko1','kiko2');
    UPDATE public.pitches SET active=true WHERE id='kiko' AND venue_id='kiko' AND formats=ARRAY[11];
END
$kiko$;
COMMIT;
