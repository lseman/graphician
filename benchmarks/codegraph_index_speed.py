"""Record pinned CodeGraph CLI costs on the same frozen incremental corpus.

Changed-file hash publication and added declaration presence are checked. These
checks do not claim canonical graph equivalence with Graphician.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
from pathlib import Path

from benchmarks.five_tool_check import measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--node', type=Path, required=True)
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.workspace.mkdir(parents=True, exist_ok=False)
    files = json.loads(args.manifest.read_text())['stdlib_python']['files']
    env = {**os.environ, 'CODEGRAPH_TELEMETRY': '0', 'CODEGRAPH_NO_DAEMON': '1', 'CODEGRAPH_NO_WATCH': '1'}
    command = [str(args.node), str(args.cli)]
    report = {'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
              'cli_sha256': hashlib.sha256(args.cli.read_bytes()).hexdigest(),
              'builds': [], 'updates': [],
              'limitations': ['CLI hash publication and declaration checks, not full graph parity',
                              'Default CodeGraph concurrency; Graphician uses two parser threads and no process pool',
                              'Warm filesystem caches; watchers and daemon disabled']}
    for repetition in range(3):
        root = args.workspace / str(repetition)
        for name, source in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
        row = measure([*command, 'init', '--yes', str(root)], args.workspace / f'build-{repetition}.log', env)
        if row['status'] != 'ok':
            raise RuntimeError(row)
        with sqlite3.connect(root / '.codegraph/codegraph.db') as connection:
            row['indexed_files'] = connection.execute('SELECT COUNT(*) FROM files').fetchone()[0]
            row['nodes'] = connection.execute('SELECT COUNT(*) FROM nodes').fetchone()[0]
        report['builds'].append(row)
    root = args.workspace / '0'
    path = root / 'asyncio/tasks.py'
    original = files['asyncio/tasks.py']
    database = root / '.codegraph/codegraph.db'
    def stored_hash():
        with sqlite3.connect(database) as connection:
            rows = connection.execute("SELECT content_hash FROM files WHERE path LIKE '%asyncio/tasks.py'").fetchall()
            assert len(rows) == 1, rows
            return rows[0][0]
    for kind in ('declaration', 'body', 'comment'):
        path.write_text(original)
        reset = measure([*command, 'sync', str(root)], args.workspace / f'reset-{kind}.log', env)
        if reset['status'] != 'ok':
            raise RuntimeError(reset)
        for iteration in range(5):
            previous = stored_hash()
            if kind == 'declaration':
                source = original + f'\n\ndef graphician_benchmark_added_{iteration}():\n    return None\n'
            elif kind == 'body':
                needle = 'return _current_tasks.get(loop)'
                assert original.count(needle) == 1
                source = original.replace(needle, needle + f' if {iteration % 2 == 0} else None')
            else:
                source = original + f'\n# benchmark body revision {iteration}\n'
            path.write_text(source)
            row = measure([*command, 'sync', str(root)], args.workspace / f'{kind}-{iteration}.log', env)
            if row['status'] != 'ok' or previous == stored_hash():
                raise RuntimeError(row)
            row.update(edit_kind=kind, iteration=iteration, changed_hash_published=True)
            if kind == 'declaration':
                with sqlite3.connect(database) as connection:
                    names = {r[0] for r in connection.execute("SELECT name FROM nodes WHERE name LIKE 'graphician_benchmark_added_%'")}
                assert names == {f'graphician_benchmark_added_{iteration}'}, names
                row['declaration_replaced'] = True
            report['updates'].append(row)
    args.output.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
