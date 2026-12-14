"""Emit the pending transaction. This command never connects to a database."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FILES = (
    HERE/'proteger_correcciones.sql',
    REPO/'fixes/knockout_penalties_regulation.sql',
    REPO/'fixes/roster_import_normalization.sql',
    REPO/'fixes/kiko_serra_preproduccion.sql',
)
WRAPPER = re.compile(r'(?im)^(BEGIN|COMMIT);[ \t]*$')


if __name__=='__main__':
    data = subprocess.check_output([sys.executable,str(HERE/'generar.py')],text=True)
    print('BEGIN;')
    for fragment in (*(p.read_text() for p in FILES),data):
        print(WRAPPER.sub('',fragment))
    print('COMMIT;')
