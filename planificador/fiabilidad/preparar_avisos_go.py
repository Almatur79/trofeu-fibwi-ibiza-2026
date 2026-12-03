"""Build a local govulncheck v1 index using the official golang/vulndb OSV records."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import shutil


def prepare(source, target):
    records = []
    modules = defaultdict(list)
    entries = target / 'ID'
    index = target / 'index'
    for folder in (entries, index):
        folder.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob('GO-*.json')):
        data = json.loads(path.read_text())
        if path.stem != data['id']:
            raise ValueError(f'Identificador de aviso inesperado en {path}')
        record = {key: data[key] for key in ('id', 'modified')}
        records.append(record)
        for name in {item['package']['name'] for item in data.get('affected', [])}:
            modules[name].append(record)
        shutil.copyfile(path, entries / path.name)
    if not records:
        raise ValueError(f'No se encontraron avisos OSV en {source}')

    # Without a version cutoff, govulncheck examines every indexed advisory
    # for the module and evaluates its version ranges from the original OSV.
    files = {
        'db': {'modified': max(item['modified'] for item in records)},
        'vulns': records,
        'modules': [{'path': name, 'vulns': modules[name]} for name in sorted(modules)],
    }
    for name, value in files.items():
        (index / f'{name}.json').write_text(json.dumps(value))
    print(f'{len(records)} avisos OSV y {len(modules)} módulos.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Directorio data/osv de golang/vulndb')
    parser.add_argument('target', type=Path, help='Directorio de salida para el índice local')
    args = parser.parse_args()
    prepare(args.source, args.target)
