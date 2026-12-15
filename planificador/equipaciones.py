"""Decode and re-encode private uploads as small public kit illustrations."""
import base64
import binascii
from io import BytesIO
import re

from PIL import Image, ImageOps, UnidentifiedImageError


def normalize_kit(value):
    return normalize_image(value,320,180000)


def normalize_crest(value):
    return normalize_image(value,192,70000)


def normalize_image(value,max_side,max_output):
    if value is None:
        return None
    if not isinstance(value,str) or len(value)>180000:
        raise ValueError('Imagen inválida o demasiado grande.')
    match=re.fullmatch(r'data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)',value)
    if not match:
        raise ValueError('Usa una imagen PNG, JPEG o WebP.')
    try:
        raw=base64.b64decode(match[2],validate=True)
        with Image.open(BytesIO(raw),formats=['PNG','JPEG','WEBP']) as source:
            if source.format.lower()!=match[1] or max(source.size)>1024 or getattr(source,'n_frames',1)!=1:
                raise ValueError('Formato, dimensiones o animación no admitidos.')
            image=ImageOps.exif_transpose(source).convert('RGBA')
        image.thumbnail((max_side,max_side))
        with BytesIO() as output:
            image.save(output,'WEBP',quality=82,method=3)
            encoded='data:image/webp;base64,'+base64.b64encode(output.getvalue()).decode('ascii')
        if len(encoded)>max_output:
            raise ValueError('Imagen demasiado grande tras optimizar.')
        return encoded
    except (OSError,binascii.Error,UnidentifiedImageError,Image.DecompressionBombError) as exc:
        raise ValueError('Imagen dañada o no admitida.') from exc
