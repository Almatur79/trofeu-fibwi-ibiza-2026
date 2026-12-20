"""Measure response bodies on private Render without generating traffic or exposing personal data."""
import gzip
import json
import os
from urllib.error import HTTPError
from urllib.request import Request

from aprovisionar import RENDER, mask, require
from certificar import session


def main():
    invitation = os.environ.get('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    require(bool(invitation),'Falta invitación de certificación.')
    mask(invitation)
    opener = session(invitation)

    def sample(path, etag=None):
        headers={'Accept-Encoding':'gzip'}
        if etag:
            headers['If-None-Match']=etag
        request=Request(RENDER+path,headers=headers)
        try:
            response=opener.open(request,timeout=25)
        except HTTPError as error:
            response=error
        with response:
            wire=response.read(2_000_001)
            encoding=response.headers.get('Content-Encoding','identity')
            require(len(wire)<=2_000_000,'Cuerpo inesperado al medir transferencia.')
            body=gzip.decompress(wire) if encoding=='gzip' else wire
            result={'http':response.code,'bytes_cuerpo':len(wire),'codificación':encoding}
            return result,body,response.headers.get('ETag')

    landing,_,_=sample('/')
    current,body,tag=sample('/api/publico')
    require(landing['http']==current['http']==200 and bool(tag),'No se pudo medir la copia HTTPS.')
    inventory=json.loads(body)
    require(inventory.get('matchCount')==145 and len(inventory.get('teams',[]))==53,'Inventario inesperado.')
    require(not {'players','coaches','votes','matchEvents'} & inventory.keys(),'La copia contiene una colección reservada.')
    cached,_,_=sample('/api/publico',tag)
    require(cached['http']==304 and cached['bytes_cuerpo']==0,'La revalidación debería responder 304 sin cuerpo.')
    quiz,_,_=sample('/lib/quiz/Trofeu_Quiz_Challenge_2026.json')
    require(quiz['http']==200,'El banco del Quiz no está disponible.')
    print('::notice::'+json.dumps({'portada':landing,'inventario':current,'revalidación':cached,'quiz':quiz},
                                  ensure_ascii=False),flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit('Medición HTTPS interrumpida: '+type(error).__name__) from None
