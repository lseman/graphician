"""Compare one-shot tool-search responses with the frozen pre-projection path.

Both variants use the same implementation except for _tool_response. Each sample
runs in a fresh process. Complete JSON responses must match, including hints and
IDs; error responses are never successful timing samples.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from graphician.persistence.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
RUNNER = '''import ast,json,sys,time
from pathlib import Path
from graphician.interfaces.cli import response
if sys.argv[2]=='baseline':
    tree=ast.parse(Path(sys.argv[3]).read_text())
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_tool_response')
    namespace=dict(vars(response))
    exec(compile(ast.Module(body=[function],type_ignores=[]),'<baseline-response>','exec'),namespace)
    response._tool_response=namespace['_tool_response']
started=time.perf_counter()
result=response.tool_response(sys.argv[1],'search',json.loads(sys.argv[4]))
elapsed=(time.perf_counter()-started)*1000
status=Path('/proc/self/status').read_text()
peak=int(next(line.split()[1] for line in status.splitlines() if line.startswith('VmHWM:')))
print(json.dumps({'request_ms':elapsed,'peak_rss_kib':peak,'result':result}))
'''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    baseline = ROOT / 'benchmarks/baselines/tool_response_2026_12_21.py'
    report = {'python': sys.version, 'source_database': str(args.database),
              'baseline_sha256': digest(baseline),
              'response_source_sha256': digest(ROOT/'src/graphician/interfaces/cli/response/__init__.py'),
              'samples': [], 'summaries': [], 'complete_response_parity': True,
              'limitations': ['One-shot tool search only; persistent MCP graph reuse is unchanged',
                              'Prepared projections, warm OS caches, fresh process per sample',
                              'Request timing excludes interpreter/import startup',
                              'A description fallback can materialize all nodes',
                              'No search-ranking or retrieval-policy change']}
    queries = [('literal', 'plan_call_resolution'), ('literal', 'ExtractionPipeline'),
               ('literal', 'rebuild_fts'), ('fuzzy', 'plncalresoluton'),
               ('description', 'renew lease deadline')]
    with tempfile.TemporaryDirectory(prefix='graphician-tool-search-') as temporary:
        database = Path(temporary)/'index.db'
        with sqlite3.connect(args.database) as source, sqlite3.connect(database) as target:
            source.backup(target)
        with GraphStore(database) as store:
            store.prepare_search()
            report['nodes'] = int(store.conn.execute('SELECT COUNT(*) FROM nodes').fetchone()[0])
            report['edges'] = int(store.conn.execute('SELECT COUNT(*) FROM edges').fetchone()[0])
        report['prepared_database_sha256'] = digest(database)
        for kind, query in queries:
            params = json.dumps({'query': query, 'limit': 20})
            reference = None
            for iteration in range(args.repeats):
                for variant in (('baseline', 'current') if iteration % 2 == 0 else ('current', 'baseline')):
                    completed = subprocess.run([sys.executable, '-c', RUNNER, str(database), variant,
                        str(baseline), params], check=True, capture_output=True, text=True, timeout=20,
                        env={**os.environ, 'PYTHONPATH': str(ROOT/'src')})
                    row = json.loads(completed.stdout)
                    if 'error' in row['result'] or (kind == 'literal' and not row['result'].get('hits')):
                        raise RuntimeError(f'Unsuccessful search: {row}')
                    canonical = json.dumps(row['result'], sort_keys=True)
                    if reference is None:
                        reference = canonical
                    if canonical != reference:
                        raise RuntimeError(f'Response parity failure: {query}, {variant}')
                    report['samples'].append({'query': query, 'kind': kind, 'iteration': iteration,
                        'variant': variant, 'response_sha256': hashlib.sha256(canonical.encode()).hexdigest(), **row})
            summary = {'query': query, 'kind': kind}
            for variant in ('baseline', 'current'):
                rows = [r for r in report['samples'] if r['query'] == query and r['variant'] == variant]
                summary[variant+'_ms'] = statistics.median(r['request_ms'] for r in rows)
                summary[variant+'_rss_kib'] = statistics.median(r['peak_rss_kib'] for r in rows)
            report['summaries'].append(summary)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report['summaries']))


if __name__ == '__main__':
    main()
