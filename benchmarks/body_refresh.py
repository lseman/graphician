"""Time committed body-only edits on the lifecycle indexes, retaining failures."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from benchmarks.five_tool_check import TOOLS, commands, measure


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--matrix', type=Path, required=True)
    p.add_argument('--lifecycle', type=Path, required=True)
    args = p.parse_args()
    config = argparse.Namespace(**json.loads((args.matrix / 'report.json').read_text())['configuration'])
    config.gitnexus_package = Path(config.gitnexus_package)
    report = {'matrix': str(args.matrix), 'lifecycle': str(args.lifecycle), 'runs': []}
    for tool in TOOLS:
        run = args.lifecycle / tool
        root, output = run / 'source', run / 'output'
        name = 'lifecycle-' + tool
        env = {**os.environ, 'GRAPHICIAN_WORKERS': '1', 'CBM_CACHE_DIR': str(output / 'cache'),
               'GITNEXUS_HOME': str(args.lifecycle / 'gitnexus-home'),
               'GITNEXUS_STORAGE_PATH': str(output / 'gitnexus')}
        command = commands(tool, root, output, name, config)
        if tool == 'graphician':
            command[-2] = 'update'
        elif tool == 'codegraph':
            command = [config.codegraph, 'sync', str(root)]
        previous = 'None'
        for iteration in range(3):
            path = root / 'asyncio/tasks.py'
            source = path.read_text()
            old = f'def graphician_benchmark_added_2():\n    return {previous}\n'
            new = f'def graphician_benchmark_added_2():\n    return {iteration + 1}\n'
            if source.count(old) != 1:
                raise ValueError('expected exactly one prior benchmark body')
            path.write_text(source.replace(old, new))
            previous = str(iteration + 1)
            subprocess.run(['git', '-C', str(root), 'add', 'asyncio/tasks.py'], check=True)
            subprocess.run(['git', '-C', str(root), '-c', 'user.name=Benchmark', '-c',
                            'user.email=benchmark@localhost', '-c', 'core.hooksPath=/dev/null',
                            'commit', '-qm', f'Body edit {iteration}'], check=True)
            row = measure(command, run / f'body-refresh-{iteration}.stdout', env)
            row.update(tool=tool, iteration=iteration, source_change=new)
            # This experiment measures update-command cost; unlike the added-
            # definition experiment, it does not score body retention in every
            # native format. Success is not proof of semantic body freshness.
            report['runs'].append(row)
            (args.lifecycle / 'body-report.json').write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
