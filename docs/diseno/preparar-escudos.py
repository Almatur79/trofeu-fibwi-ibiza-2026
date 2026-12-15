"""Optimise verified originals and generate a preproduction-only import."""
import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def optimise(path):
    if path.stat().st_size > 10_000_000:
        raise ValueError(f'Archivo demasiado grande: {path.name}')
    original = path.read_bytes()
    with Image.open(BytesIO(original), formats=['PNG', 'JPEG', 'WEBP']) as source:
        if max(source.size) > 4096 or getattr(source, 'n_frames', 1) != 1:
            raise ValueError(f'Dimensiones o animación no admitidas: {path.name}')
        picture = ImageOps.exif_transpose(source).convert('RGBA')
    picture.thumbnail((192,192), Image.Resampling.LANCZOS)
    output = BytesIO()
    picture.save(output,'WEBP',quality=82,method=3)
    result = output.getvalue()
    if len(result)>52_000:
        raise ValueError(f'Escudo optimizado demasiado grande: {path.name}')
    return result, digest(original)


def inventory():
    rows = (ROOT/'escudos-pendientes.md').read_text()
    return {key: (category,name) for category,name,key in re.findall(
        r'^\| ([^|]+?) \| ([^|]+?) \| `([a-z0-9-]+)` \|$', rows, re.MULTILINE)}


def sql_literal(value):
    return "'" + value.replace("'", "''") + "'"


def prepare(manifest, output):
    teams = inventory()
    seen = set()
    rows = []
    provenance = []
    items=json.loads(manifest.read_text())
    for item in items:
        if not item['equipos'] or any(not item[key].strip() for key in ('club','permiso')):
            raise ValueError('Cada escudo necesita club, destinos y permiso de uso.')
        for key in ('pagina','original'):
            parsed = urlsplit(item[key])
            if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError(f'URL HTTPS inválida: {key}')
        path = (manifest.parent/item['archivo']).resolve()
        if not path.is_relative_to(manifest.parent.resolve()):
            raise ValueError('El original debe estar en el directorio del manifiesto.')
        image, original_hash = optimise(path)
        image_hash = digest(image)
        encoded = 'data:image/webp;base64,' + base64.b64encode(image).decode()
        for team in item['equipos']:
            if team not in teams or team in seen:
                raise ValueError(f'Equipo desconocido o repetido: {team}')
            seen.add(team)
            category,name = teams[team]
            rows.append('('+','.join(map(sql_literal, (team,category,name,encoded)))+')')
        image_file = f'{image_hash}.webp'
        output.mkdir(parents=True,exist_ok=True)
        (output/image_file).write_bytes(image)
        provenance.append({key:item[key] for key in ('club','equipos','pagina','original','permiso')} |
                          {'sha256_original':original_hash,'sha256_webp':image_hash,'webp':image_file})
    if not rows:
        raise ValueError('El manifiesto no contiene originales verificados.')
    values = ',\n'.join(rows)
    (output/'cargar-preproduccion.sql').write_text(f"""BEGIN;
SET LOCAL lock_timeout='8s';
LOCK TABLE public.teams IN SHARE MODE;
LOCK TABLE trofeu_private.team_crests IN SHARE ROW EXCLUSIVE MODE;
CREATE TEMP TABLE escudos_verificados (
 id text PRIMARY KEY, category_id text NOT NULL, name text NOT NULL, image text NOT NULL
) ON COMMIT DROP;
INSERT INTO escudos_verificados VALUES
{values};
DO $guard$
BEGIN
 IF (SELECT project_ref FROM trofeu_private.preprod_identity WHERE id=1) IS DISTINCT FROM 'xlazediodcplxnkusakb'
 OR (SELECT count(*) FROM public.teams)<>51
 OR EXISTS(SELECT FROM escudos_verificados i LEFT JOIN public.teams t ON t.id=i.id
           WHERE (t.category_id,t.name) IS DISTINCT FROM (i.category_id,i.name))
 OR EXISTS(SELECT FROM escudos_verificados i JOIN trofeu_private.team_crests c ON c.team_id=i.id
           WHERE c.image<>i.image)
 THEN RAISE EXCEPTION 'Proyecto, correspondencia o escudos existentes incompatibles';
 END IF;
END
$guard$;
INSERT INTO trofeu_private.team_crests(team_id,image)
SELECT id,image FROM escudos_verificados ON CONFLICT(team_id) DO NOTHING;
COMMIT;
""")
    (output/'procedencia.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(items)} originales, {len(seen)} equipos. Pendientes: {len(teams)-len(seen)}.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifiesto',type=Path)
    parser.add_argument('salida',type=Path)
    args=parser.parse_args()
    prepare(args.manifiesto,args.salida)
