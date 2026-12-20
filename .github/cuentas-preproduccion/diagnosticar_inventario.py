"""Read-only diagnosis of the HTTPS inventory; no operator credentials required."""
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, Request
from aprovisionar import CheckFailed, NoRedirect, RENDER, http, mask, require
from certificar import session
from verificar_145 import compare

def numeric_header(headers, key):
    value = headers.get(key, "")
    return value if re.fullmatch(r"[0-9]{1,6}", value) else "ausente"

def get(opener, etag=None):
    req = Request(RENDER + "/api/publico", headers={"If-None-Match": etag} if etag else {})
    start = time.monotonic()
    try:
        try:
            response = opener.open(req, timeout=30)
        except HTTPError as exc:
            response = exc
        with response:
            status = response.code
            elapsed = round((time.monotonic() - start) * 1000)
            age = numeric_header(response.headers, "X-Trofeu-Snapshot-Age")
            retry = numeric_header(response.headers, "Retry-After")
            if status == 200:
                content = response.read(1024 * 1024 + 1)
                require(len(content) <= 1024 * 1024, "Inventario demasiado grande.")
                compare(json.loads(content))
                tag = response.headers.get("ETag")
                require(bool(tag) and bool(re.fullmatch(r'(?:W/)?"[a-f0-9]{64}"', tag)), "ETag no válido.")
                print(f"HTTP 200; inventario 145/53 cotejado; {elapsed} ms; edad={age}s.", flush=True)
                return status, tag
            if status == 304:
                print(f"HTTP 304; {elapsed} ms; edad={age}s.", flush=True)
                return status, etag
            data = response.read(512).strip()
            source = {
                b"Calendario temporalmente no disponible": "snapshot sin copia vigente",
                b"Capacidad temporalmente superada": "limite de concurrencia",
                b"Servicio temporalmente no disponible": "proxy hacia backend"
            }.get(data, "respuesta no identificada")
            print(f"HTTP {status}; {elapsed} ms; Retry-After={retry}; origen={source}.", flush=True)
            return status, None
    except (URLError, TimeoutError, ValueError):
        print("Error de transporte o formato; sin volcar datos.", flush=True)
        return 0, None

def main():
    invitation = os.environ.pop("TROFEU_GATEWAY_TEST_INVITATION", "").strip()
    mask(invitation)
    require(bool(invitation), "Falta la invitacion existente de ensayo.")
    http(build_opener(NoRedirect()), RENDER, "/api/publico", status=401, stage="Cierre anonimo")
    opener = session(invitation)
    attempts = []
    tag = None
    for i in range(4):
        if i:
            time.sleep(6)
        status, current = get(opener)
        attempts.append(status)
        if status == 200:
            tag = current
    conditional = 0
    if tag:
        conditional, _ = get(opener, tag)
    print(f"Resumen: {attempts.count(200)}/4 lecturas 200, revalidacion HTTP {conditional}.", flush=True)
    require(attempts == [200]*4 and conditional == 304, "No todas las lecturas HTTPS y la revalidacion fueron correctas; revisar diagnostico.")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        message = str(error) if isinstance(error, CheckFailed) else "Fallo de diagnostico: " + type(error).__name__
        print("::error::" + message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"), flush=True)
        raise SystemExit(1) from None
