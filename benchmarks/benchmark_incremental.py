"""Alternate package versions on identical sources and compare full native facts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path

from benchmarks.five_tool_check import measure


def graph_digest(database):
    """Canonical graph contents, including source and multiplicity; omit time/IDs."""
    with sqlite3.connect(database) as c:
        nodes = [(*row[:6], json.loads(row[6]), row[7]) for row in c.execute(
            'SELECT qualified_name,kind,name,source_uri,line_start,line_end,properties,source_text '
            'FROM nodes ORDER BY qualified_name')]
        edges = [(*row[:5], json.loads(row[5])) for row in c.execute(
            'SELECT a.qualified_name,b.qualified_name,e.kind,e.confidence,e.conf_class,e.properties '
            'FROM edges e JOIN nodes a ON e.src_id=a.id JOIN nodes b ON e.dst_id=b.id')]
    # Sort encoded edges to preserve parallel-edge multiplicity without comparing
    # dictionaries; temporal revision stamps and internal row IDs are excluded.
    payload = json.dumps([nodes, sorted(json.dumps(e, sort_keys=True) for e in edges)], sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--baseline-package', type=Path, required=True)
    p.add_argument('--edit-kind', choices=['comment', 'declaration', 'body'], default='comment')
    p.add_argument('--repetitions', type=int, default=7)
    p.add_argument('--build-repetitions', type=int, default=1)
    args = p.parse_args()
    if args.repetitions < 1 or args.build_repetitions < 1:
        p.error('repetitions must be positive')
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=False)
    root = workspace / 'source'
    root.mkdir()
    files = json.loads(args.manifest.read_text())['stdlib_python']['files']
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    packages = {'before': str(args.baseline_package.resolve()),
                'after': str(Path(__file__).resolve().parents[1] / 'src')}
    report = {'packages': packages, 'builds': [], 'updates': [], 'all_graphs_equal': True, 'edit_kind': args.edit_kind, 'build_repetitions': args.build_repetitions}
    for repetition in range(args.build_repetitions):
        order = tuple(packages) if repetition % 2 == 0 else tuple(reversed(packages))
        for variant in order:
            # Every build gets a new database; the first pair remains the update baseline.
            filename = f'{variant}.db' if repetition == 0 else f'{variant}-clean-{repetition}.db'
            command = [sys.executable, '-m', 'graphician', '--db', str(workspace / filename),
                       'build', str(root)]
            env = {**os.environ, 'PYTHONPATH': packages[variant], 'GRAPHICIAN_WORKERS': '1'}
            row = measure(command, workspace / f'build-{variant}-{repetition}.stdout', env)
            if row['status'] != 'ok':
                raise RuntimeError(row)
            row.update(variant=variant, repetition=repetition,
                       graph_sha256=graph_digest(workspace / filename),
                       database_bytes=(workspace / filename).stat().st_size)
            report['builds'].append(row)
    if len({r['graph_sha256'] for r in report['builds']}) != 1:
        raise RuntimeError('clean build graph changed')
    path = root / 'asyncio/tasks.py'
    original = path.read_text()
    # A trailing module comment changes file content without touching interfaces;
    # subsequent rounds replace it, keeping line counts fixed.
    for iteration in range(args.repetitions):
        if args.edit_kind == 'declaration':
            path.write_text(original + f'\n\ndef graphician_benchmark_added_{iteration}():\n    return None\n')
        elif args.edit_kind == 'body':
            needle = 'return _current_tasks.get(loop)'
            if original.count(needle) != 1:
                raise RuntimeError('body-edit precondition failed')
            path.write_text(original.replace(needle, needle + f' if {iteration % 2 == 0} else None'))
        else:
            path.write_text(original + f'\n# benchmark body revision {iteration}\n')
        hashes = []
        for variant in (('before', 'after') if iteration % 2 == 0 else ('after', 'before')):
            command = [sys.executable, '-m', 'graphician', '--db', str(workspace / f'{variant}.db'),
                       'update', str(root)]
            env = {**os.environ, 'PYTHONPATH': packages[variant], 'GRAPHICIAN_WORKERS': '1'}
            row = measure(command, workspace / f'update-{iteration}-{variant}.stdout', env)
            if row['status'] != 'ok':
                raise RuntimeError(row)
            row.update(variant=variant, iteration=iteration,
                       graph_sha256=graph_digest(workspace / f'{variant}.db'))
            hashes.append(row['graph_sha256'])
            report['updates'].append(row)
        if len(set(hashes)) != 1:
            raise RuntimeError('updated graph changed')
        (workspace / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
