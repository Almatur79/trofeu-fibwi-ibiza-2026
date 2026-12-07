"""Validación previa de plantillas XLSX; no persiste ni publica datos."""
from io import BytesIO
from zipfile import ZipFile, BadZipFile
from openpyxl import load_workbook
import hashlib
import unicodedata

def normal(value):
    return unicodedata.normalize("NFC", str(value or "").strip()).casefold()

def preview(raw, team, category):
    if not isinstance(raw, bytes) or len(raw)>1024*1024:
        raise ValueError("Archivo demasiado grande o inválido")
    try:
        with ZipFile(BytesIO(raw)) as z:
            entries=z.infolist()
            if len(entries)>100 or sum(e.file_size for e in entries)>8*1024*1024:
                raise ValueError("Archivo descomprimido demasiado grande")
            if any("vbaproject" in e.filename.lower() or "externallinks" in e.filename.lower() for e in entries):
                raise ValueError("Macros y enlaces externos no permitidos")
        book=load_workbook(BytesIO(raw), read_only=True, data_only=False, keep_links=False)
    except (BadZipFile, OSError, KeyError) as exc:
        raise ValueError("Excel inválido") from exc
    try:
        if "Plantilla" not in book.sheetnames:
            raise ValueError("Falta la hoja Plantilla")
        s=book["Plantilla"]
        if s.max_row>206 or s.max_column>4:
            raise ValueError("Dimensiones de plantilla inválidas")
        if normal(s["B2"].value)!=normal(team) or normal(s["B3"].value)!=normal(category):
            raise ValueError("Equipo o categoría incorrectos")
        if [c.value for c in s[5]]!=["Dorsal","Nombre","Apellidos","Función"]:
            raise ValueError("Encabezados incorrectos")
        rows=[]; errors=[]; numbers=set(); people=set()
        for i,cells in enumerate(s.iter_rows(min_row=6,max_col=4),6):
            if all(c.value is None for c in cells): continue
            if any(c.data_type=="f" for c in cells):
                errors.append(f"Fila {i}: fórmulas no permitidas"); continue
            dorsal,name,surname,role=[c.value for c in cells]
            role=normal(role)
            if role not in ("jugador","entrenador","delegado") or any(not isinstance(v,str) or not v.strip() or len(v.strip())>100 or any(ord(c)<32 for c in v) for v in (name,surname)):
                errors.append(f"Fila {i}: nombre, apellidos o función inválidos"); continue
            if role=="jugador":
                if type(dorsal) is not int or not 1<=dorsal<=99 or dorsal in numbers:
                    errors.append(f"Fila {i}: dorsal inválido o duplicado"); continue
                numbers.add(dorsal)
            elif dorsal not in (None,""):
                errors.append(f"Fila {i}: técnico con dorsal"); continue
            key=(normal(name),normal(surname),role)
            if key in people:
                errors.append(f"Fila {i}: persona duplicada"); continue
            people.add(key)
            rows.append(dict(dorsal=dorsal if role=="jugador" else None,nombre=name.strip(),apellidos=surname.strip(),funcion=role))
        if not numbers: errors.append("Debe incluir al menos un jugador")
        return dict(valid=not errors,errors=errors,rows=rows if not errors else [],digest=hashlib.sha256(raw).hexdigest())
    finally:
        book.close()
