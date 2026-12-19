"""Disposable Render benchmark. Externally exposes only a generic health check."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import subprocess
import threading


class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/healthz':
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_):
        pass


def benchmark():
    pg = max(Path('/usr/lib/postgresql').glob('*/bin/pg_ctl'),
             key=lambda path: int(path.parts[-3]))
    # No inherited application or database credentials enter the benchmark.
    environment = {
        'PATH': f'{pg.parent}:/usr/local/bin:/usr/bin:/bin',
        'TROFEU_CERT_OPERATIVA': '1',
        'TROFEU_CERT_CARGA_SOSTENIDA': '1',
        'TROFEU_CERT_VENTANA_LLEGADA': '10',
        'TROFEU_CERT_PASARELA': '/usr/local/bin/trofeu-gateway',
    }
    command = ['bash', 'docs/certificacion/calendario-145/ensayar.sh']
    load = subprocess.run(command, env=environment, check=False, timeout=360)
    print(f'Escrituras bajo carga terminadas con código {load.returncode}', flush=True)
    environment['TROFEU_CERT_CACHE'] = '1'
    cache = subprocess.run(command, env=environment, check=False, timeout=180)
    print(f'Sincronización de resultados, clasificaciones y cruces terminada con código {cache.returncode}',
          flush=True)
    print(f'Ensayo PostgreSQL aislado terminado con código {load.returncode or cache.returncode}', flush=True)


def external():
    if (os.getenv('RENDER_SERVICE_ID') != 'srv-dchpsjc0916s73e5mus0'
            or os.getenv('RENDER_EXTERNAL_URL') != 'https://trofeu-ibiza-ensayo-efimero.onrender.com'
            or os.getenv('PREPROD_SUPABASE_REF') != 'pewfuuirqfvcxmjezmtr'
            or os.getenv('TROFEU_PUBLIC_VIEW') != 'off'
            or os.getenv('TROFEU_PUBLIC_SQUADS') != 'off'):
        raise SystemExit('Ensayo HTTPS: contexto de aislamiento incorrecto.')
    threading.Thread(target=external_benchmark, daemon=True).start()
    # Keep the private application as the container entry point.
    from runpy import run_path
    run_path('planificador/preproduccion/render/servicio.py', run_name='__main__')


def external_benchmark():
    result = subprocess.run(
        ['python','-u','planificador/preproduccion/render/ensayo/https_externo.py'],
        check=False, timeout=360,
    )
    print(f'Ensayo Supabase HTTPS terminado con código {result.returncode}', flush=True)


if __name__ == '__main__':
    if os.getenv('TROFEU_ENSAYO_MANAGED') == '1':
        external()
        raise SystemExit
    with HTTPServer(('0.0.0.0', int(os.environ.get('PORT', '10000'))), Health) as server:
        threading.Thread(target=benchmark, daemon=True).start()
        server.serve_forever()
