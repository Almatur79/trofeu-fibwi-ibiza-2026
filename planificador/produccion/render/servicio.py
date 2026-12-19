"""Production entry point. Identifies the database before the HTTP listener starts."""
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from preproduccion.render.servicio import CA, PRODUCTION, connect, serve


def settings(env):
    ref = env.get('PROD_SUPABASE_REF','')
    host = env.get('PROD_POOLER_HOST','')
    origin = env.get('RENDER_EXTERNAL_URL','')
    password = env.get('PROD_DB_PASSWORD','')
    invitation = env.get('PROD_ORG_INVITATION','')
    key = env.get('PROD_SUPABASE_KEY','')
    mode = env.get('PROD_PUBLIC_MODE','closed')
    if ref != PRODUCTION or not re.fullmatch(r'aws-[0-9]+-eu-west-1\.pooler\.supabase\.com',host):
        raise ValueError('Destino de producción incorrecto')
    if (not re.fullmatch(r'https://[a-z0-9-]+\.onrender\.com',origin)
            or urlsplit(origin).hostname in {'trofeu-ibiza-preproduccion.onrender.com','trofeu-ibiza-ensayo-efimero.onrender.com'}):
        raise ValueError('Origen de producción incorrecto')
    if (len(password)<16 or not re.fullmatch(r'[!-~]{32,128}',invitation)
            or not re.fullmatch(r'sb_publishable_[a-zA-Z0-9_-]+',key)):
        raise ValueError('Credenciales de producción incorrectas')
    if mode not in {'closed','approved'}:
        raise ValueError('Modo de publicación desconocido')
    dsn=f'postgresql://trofeu_prod.{ref}:{quote(password,safe="")}@{host}:5432/postgres?sslmode=verify-full&sslrootcert={CA}'
    return ref,origin,dsn,key,invitation.encode(),mode=='approved'


def main():
    ref,origin,dsn,key,invitation,public=settings(os.environ)
    if not CA.is_file():
        raise ValueError('Certificado de producción ausente')
    with connect(dsn) as db:
        db.execute('begin')
        row=db.execute('select project_ref from trofeu_private.production_identity where id=1').fetchone()
        if not row or row['project_ref']!=ref:
            raise ValueError('Identidad de base de producción incorrecta')
    serve(ref,origin,dsn,key,invitation,release=True,public=public)


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        sys.exit('Servicio de producción no iniciado: '+type(error).__name__)
