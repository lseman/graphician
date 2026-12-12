"""Sample detached-process memory and time committed one-file refreshes.

This is a separate experiment from the five-tool latency matrix. Memory sampling
perturbs execution. RSS sums double count shared pages; PSS apportions them.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from benchmarks.five_tool_check import TOOLS, commands, measure, native_facts
from benchmarks.process_memory import sampled_memory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--matrix', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=False)
    original = json.loads((args.matrix / 'report.json').read_text())
    config = argparse.Namespace(**original['configuration'])
    config.gitnexus_package = Path(config.gitnexus_package)
    files = json.loads((args.matrix / 'manifest.json').read_text())['stdlib_python']['files']
    report = {'matrix': str(args.matrix), 'memory_build': [], 'memory_query': [], 'refreshes': []}

    def save():
        (workspace / 'report.json').write_text(json.dumps(report, indent=2) + '\n')

    for tool in TOOLS:
        run = workspace / tool
        root, output = run / 'source', run / 'output'
        root.mkdir(parents=True)
        output.mkdir()
        for name, source in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
        (root / '.gitignore').write_text('.codegraph/\n.gitnexus/\n')
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
        commit = ['git', '-C', str(root), '-c', 'user.name=Benchmark', '-c',
                  'user.email=benchmark@localhost', '-c', 'core.hooksPath=/dev/null', 'commit', '-qm']
        subprocess.run([*commit, 'Frozen input'], check=True)
        name = 'lifecycle-' + tool
        environment = {**os.environ, 'GRAPHICIAN_WORKERS': '1', 'CBM_CACHE_DIR': str(output / 'cache'),
                       'GITNEXUS_HOME': str(workspace / 'gitnexus-home'),
                       'GITNEXUS_STORAGE_PATH': str(output / 'gitnexus')}
        row = sampled_memory(commands(tool, root, output, name, config), run / 'memory-build.stdout', environment)
        row['tool'] = tool
        report['memory_build'].append(row)
        save()
        print(json.dumps(row), flush=True)
        if row['returncode']:
            continue
        row = sampled_memory(commands(tool, root, output, name, config, 'create_task'),
                             run / 'memory-query.stdout', environment)
        row['tool'] = tool
        report['memory_query'].append(row)
        save()
        command = commands(tool, root, output, name, config)
        if tool == 'graphician':
            command[-2] = 'update'
        elif tool == 'codegraph':
            command = [config.codegraph, 'sync', str(root)]
        # Graphify extract reuses its manifest; CBM and GitNexus use their normal
        # index commands. No forced full rebuild flags are added.
        for iteration in range(3):
            path = root / 'asyncio/tasks.py'
            symbol = 'graphician_benchmark_added_' + str(iteration)
            with path.open('a') as source:
                source.write(f'\n\ndef {symbol}():\n    return None\n')
            subprocess.run(['git', '-C', str(root), 'add', 'asyncio/tasks.py'], check=True)
            subprocess.run([*commit, f'One source edit {iteration}'], check=True)
            row = measure(command, run / f'refresh-{iteration}.stdout', environment)
            row.update(tool=tool, iteration=iteration, added_symbol=symbol)
            if row['status'] == 'ok':
                facts = native_facts(tool, root, output, config)
                found = [n for n in facts['nodes'] if n['name'] == symbol and n['path'] == 'asyncio/tasks.py']
                row['new_definition_visible'] = bool(found)
                row['all_added_definitions_visible'] = all(any(
                    n['name'] == 'graphician_benchmark_added_' + str(i) and n['path'] == 'asyncio/tasks.py'
                    for n in facts['nodes']) for i in range(iteration + 1))
                (run / f'refresh-{iteration}.normalized.json').write_text(json.dumps(facts))
            report['refreshes'].append(row)
            save()
            print(json.dumps(row), flush=True)
    # The four input copies in the primary matrix remain untouched.
    shutil.copyfile(args.matrix / 'manifest.json', workspace / 'original-manifest.json')
    save()


if __name__ == '__main__':
    main()
