"""Start the demonstration only against its dedicated local database."""

import argparse
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('credentials',type=Path)
parser.add_argument('--origin',help='Origen HTTPS exacto del portal privado de Codex ya habilitado')
args=parser.parse_args()
dsn=json.loads(args.credentials.read_text())['db']
target=urlsplit(dsn)
if (target.scheme!='postgresql' or target.hostname!='127.0.0.1' or target.port!=55432
        or target.path!='/trofeu_preprod_demostracion'):
    parser.error('La demostración solo admite su base de prueba local dedicada.')
environment={**os.environ,'TROFEU_SUPABASE_DB':dsn,'TROFEU_SUPABASE_AUTH':'http://127.0.0.1:55999'}
environment.pop('TROFEU_SUPABASE_KEY',None)
environment.pop('TROFEU_PREVIEW_ORIGIN',None)
cmd=[sys.executable,str(ROOT/'servidor.py'),'--integrated','--port','3000']
if args.origin:
    cmd.extend(('--bind','0.0.0.0','--preview-origin',args.origin))
os.execve(sys.executable,cmd,environment)
