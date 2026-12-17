"""Single artificial technical audience event; no sports writes."""
import hashlib
import hmac
import json
import os

from aprovisionar import mask
from certificar import session
from demo_smoke import CONTEXT, check, get, opener


def main():
    key=os.environ.pop('TROFEU_GATEWAY_TEST_INVITATION','').strip()
    check(32<=len(key)<=128,'invitación no disponible')
    mask(key)
    technical=session(key)
    check(get(technical,'/api/organizacion/audiencia')[0]==401,'informe sin rol')
    token=hmac.new(key.encode(),CONTEXT.encode(),hashlib.sha256).hexdigest()
    mask(token)
    demo=opener()
    check(get(demo,'/demostracion/'+token)[0]==200,'demostración no responde')
    check(get(demo,'/api/organizacion/audiencia')[0]==403,'la demostración permite consultar audiencia')
    status,data,_=get(demo,'/api/publico')
    snapshot=json.loads(data) if status==200 else {}
    check(snapshot.get('matchCount')==145 and len(snapshot.get('teams',[]))==53,'inventario distinto')
    payload=json.dumps({'visitor':'37c166d0b18b4849a150c54905a70900',
                        'page':'more','device':'desktop','language':'es'}).encode()
    check(get(technical,'/api/audiencia/visita','POST',payload)[0]==204,'recogida técnica no disponible')
    print('::notice::Preproducción: un evento sintético técnico enviado; demostración e informe protegido verificados.')


if __name__=='__main__':
    main()
