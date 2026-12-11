-- Ejecutar solo en una ventana autorizada de preproducción.
BEGIN;
DO $kiko$
BEGIN
    IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1)
        IS DISTINCT FROM 'xlazediodcplxnkusakb' THEN
        RAISE EXCEPTION 'Proyecto de preproducción incorrecto';
    END IF;
    LOCK TABLE public.matches, public.field_assignments, public.pitches IN SHARE ROW EXCLUSIVE MODE;
    IF EXISTS (SELECT 1 FROM public.matches WHERE pitch_id='kiko')
       OR EXISTS (SELECT 1 FROM public.field_assignments WHERE pitch_id='kiko') THEN
        RAISE EXCEPTION 'Kiko F11 tiene referencias. Revisión manual requerida';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.pitches WHERE id='kiko' AND venue_id='kiko' AND formats=ARRAY[11])
       OR EXISTS (SELECT 1 FROM public.pitches WHERE id IN ('kiko1','kiko2')
                  AND (venue_id,formats,active) IS DISTINCT FROM ('kiko'::text,ARRAY[7,8],true)) THEN
        RAISE EXCEPTION 'Catálogo Kiko Serra incompatible';
    END IF;
    INSERT INTO public.pitches(id,venue_id,name,formats,active) VALUES
        ('kiko1','kiko','Kiko Serra 1',ARRAY[7,8],true),
        ('kiko2','kiko','Kiko Serra 2',ARRAY[7,8],true)
    ON CONFLICT (id) DO NOTHING;
    UPDATE public.pitches SET active=false WHERE id='kiko';
END
$kiko$;
COMMIT;
