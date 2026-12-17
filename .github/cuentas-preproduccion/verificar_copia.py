"""Single read-only smoke check after changing the deployed private gateway."""
import json
import os

from aprovisionar import RENDER, mask, require
from carga_privada import denied, health
from certificar import session
from verificar_145 import compare


def main():
    invitation = os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION', '').strip()
    mask(invitation)
    require(invitation, 'La invitación de prueba ya no está disponible.')
    health()
    observer = session(invitation)
    with observer.open(RENDER + '/api/publico', timeout=20) as response:
        age = response.headers.get('X-Trofeu-Snapshot-Age', '')
        require(age.isdecimal() and int(age) < 60, 'No se observó la nueva pasarela de copias.')
        compare(json.loads(response.read(512 * 1024 + 1)))
    denied()
    print('::notice::Nueva pasarela HTTPS: copia vigente, cotejo de 145 partidos y 53 equipos, sin invitación HTTP 401.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('::error::Comprobación de Render fallida (' + type(error).__name__ + ').')
        raise SystemExit(1) from None
