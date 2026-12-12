"""Inventory application/dependency bytes separately from language runtimes.

Logical regular-file sizes; symlink targets outside each root are excluded.
Production installs exclude development extras. No model weights were downloaded.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from benchmarks.five_tool_check import bytes_under


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    root = args.root.resolve()
    layouts = {
        'graphician': [root / 'graphician-runtime/lib/python3.12/site-packages'],
        'codegraph': [root / 'codegraph-runtime/node_modules'],
        'graphify': [Path('/tmp/graphify-checkout-env/lib/python3.12/site-packages'),
                     Path(__file__).resolve().parents[1] / 'repos/graphify/graphify'],
        'cbm': [root / 'cbm/codebase-memory-mcp'],
        'gitnexus': [root / 'install/node_modules'],
    }
    report = {'method': __doc__, 'tools': {}}
    for tool, paths in layouts.items():
        rows = [{'path': str(path), 'bytes': bytes_under(path) if path.is_dir() else path.stat().st_size}
                for path in paths]
        report['tools'][tool] = {'paths': rows, 'total_mib': sum(row['bytes'] for row in rows) / 2**20}
    report['node_runtime'] = {
        'path': '/home/seman/.codegraph/versions/v1.6.2/node',
        'mib': Path('/home/seman/.codegraph/versions/v1.6.2/node').stat().st_size / 2**20,
    }
    lock = root / 'install/package-lock.json'
    if lock.exists():
        data = json.loads(lock.read_text())
        report['gitnexus_installed_packages'] = len([
            key for key in data['packages'] if key and (root / 'install' / key).is_dir()])
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
