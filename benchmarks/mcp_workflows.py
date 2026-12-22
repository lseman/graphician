"""Measure real JSONL MCP workflows; score frozen source-authored labels.

Example: python benchmarks/mcp_workflows.py --source src --output result.json
Requires the pinned clones and indexes described in heldout/agent_workflows.json.
This is a deterministic tool workflow, not a claim of autonomous agent success.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import selectors
import statistics
import subprocess
import sys
import time
from pathlib import Path


class Client:
    def __init__(
        self, source: Path, db: Path, cwd: Path, *, command: list[str] | None = None,
        environment: dict[str, str] | None = None,
    ):
        env = dict(os.environ, PYTHONPATH=str(source.resolve()))
        env.update(environment or {})
        self.process = subprocess.Popen(
            command or [sys.executable, '-m', 'graphician', '--db', str(db), 'mcp-server'],
            cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, bufsize=0,
        )
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        self.buffer = b''
        self.ident = 0
        self.unsolicited = []
        self.peak_rss_kib = 0

    def send(self, message):
        self.process.stdin.write(json.dumps(message).encode() + b'\n')
        self.process.stdin.flush()

    def request(self, method, params=None):
        self.ident += 1
        started = time.perf_counter()
        self.send({'jsonrpc': '2.0', 'id': self.ident, 'method': method, 'params': params or {}})
        deadline = started + 30
        while True:
            if b'\n' not in self.buffer:
                if not self.selector.select(max(0, deadline - time.perf_counter())):
                    raise TimeoutError(method)
                chunk = os.read(self.process.stdout.fileno(), 65536)
                if not chunk:
                    raise RuntimeError('MCP server exited')
                self.buffer += chunk
                continue
            line, self.buffer = self.buffer.split(b'\n', 1)
            response = json.loads(line)
            if response.get('id') != self.ident:
                self.unsolicited.append(response)
                continue
            try:
                status = Path(f'/proc/{self.process.pid}/status').read_text()
                peak = next(row for row in status.splitlines() if row.startswith('VmHWM:'))
                self.peak_rss_kib = max(self.peak_rss_kib, int(peak.split()[1]))
            except (OSError, StopIteration):
                pass
            return response, (time.perf_counter() - started) * 1000, len(line)

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()
        self.selector.close()


def unpack(response):
    if 'error' in response:
        return {'error': response['error']}
    return json.loads(response['result']['content'][0]['text'])


def run(source, case, root, db, iterations, legacy=False):
    client = Client(source, db, root)
    rows = []
    started = time.perf_counter()
    try:
        initialize, _, _ = client.request('initialize')
        client.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        listing, _, _ = client.request('tools/list')
        for iteration in range(iterations):
            for name, arguments in [
                ('search_graph', {'query': case['query'], 'limit': 10}),
                ('context_pack', {'query': case['query'], 'token_budget': 1200}),
                ('impact', {'target': case['symbol'], 'direction': 'in', 'max_hops': 2}),
            ]:
                params = {'name': name, 'arguments': arguments}
                if legacy:
                    params = {'tool_name': 'search' if name == 'search_graph' else name, 'params': arguments}
                response, elapsed, size = client.request('tools/call', params)
                result = unpack(response)
                rows.append({'iteration': iteration, 'tool': name, 'ms': elapsed,
                             'response_bytes': size, 'result': result})
        checks = workflow_checks(case, root, rows) if case.get('file') else None
        return {'workflow_checks': checks, 'initialize': initialize, 'advertised_tools': len(listing['result']['tools']),
                'elapsed_ms': (time.perf_counter() - started) * 1000,
                'peak_rss_kib': client.peak_rss_kib, 'unsolicited': client.unsolicited,
                'rows': rows, 'legacy_envelope': legacy}
    finally:
        client.close()


def workflow_checks(case, root, rows):
    """Validate localization, source fidelity, budget and known inbound calls."""
    first = {row['tool']: row['result'] for row in rows if row['iteration'] == 0}
    search = first['search_graph']
    pack = first['context_pack']
    impact = first['impact']
    records = pack.get('context_pack', [])
    source_matches = []
    for record in records:
        path = (root / record['source_uri']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            source_matches.append(False)
            continue
        lines = path.read_text().splitlines(keepends=True)
        original = ''.join(lines[record['line_start'] - 1:record['line_end']])
        content = record['content'].rstrip('\n')
        offset = original.find(content)
        # Parsers may begin/end at a column within the boundary lines.
        source_matches.append(bool(content) and offset >= 0
                              and '\n' not in original[:offset]
                              and '\n' not in original[offset + len(content):].rstrip('\n'))
    charges = [math.ceil(len(json.dumps(record).encode()) / 4) for record in records]
    expected_callers = {a for a, b, expected in case['calls'] if expected and b == case['symbol']}
    observed_callers = {item['qualified_name'].split('::')[-1] for item in impact.get('impacted', [])}
    return {
        'search_top1': bool(search.get('hits')) and search['hits'][0]['name'] == case['symbol']
                       and search['hits'][0]['source_uri'].endswith(case['file']),
        'context_includes_target': any(r['name'] == case['symbol'] and r['source_uri'].endswith(case['file']) for r in records),
        'source_fidelity': bool(records) and all(source_matches),
        'context_budget': bool(records) and sum(charges) == pack.get('total_tokens') and sum(charges) <= 1200,
        'impact_no_error': 'error' not in impact,
        'known_inbound_callers': expected_callers <= observed_callers if expected_callers else None,
        'known_inbound_callers_count': len(expected_callers),
    }


def accuracy(case, root, db):
    from graphician.core import EdgeKind
    from graphician.persistence.store import GraphStore
    path = root / case['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == case['source_sha256']
    commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    assert commit == case['commit']
    with GraphStore(db) as store:
        graph = store.load_graph()
    def resolve(name):
        return [nid for nid, n in graph.nodes() if n.name == name and n.source_uri
                and n.source_uri.replace('\\', '/').endswith(case['file'])
                and not n.properties.get('_stub')]
    calls = {(a, b) for _, a, b, edge in graph.edges() if edge.kind is EdgeKind.CALLS}
    checks = []
    for caller, callee, expected in case['calls']:
        left, right = resolve(caller), resolve(callee)
        available = len(left) == len(right) == 1
        observed = (left[0], right[0]) in calls if available else None
        checks.append({'caller': caller, 'callee': callee, 'expected': expected,
                       'observed': observed, 'available': available,
                       'passed': available and observed == expected})
    return checks


def source_digest(source):
    digest = hashlib.sha256()
    for path in sorted(source.rglob('*.py')):
        digest.update(str(path.relative_to(source)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('src'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--iterations', type=int, default=5)
    parser.add_argument('--legacy', action='store_true')
    parser.add_argument('--database', type=Path, help='Unlabeled latency-only index override')
    parser.add_argument('--cwd', type=Path, help='Server working directory (default: database parent)')
    parser.add_argument('--query', default='parse')
    parser.add_argument('--target', default='parse')
    parser.add_argument('--repeats', type=int, default=1)
    args = parser.parse_args()
    labels = Path(__file__).parent / 'heldout/agent_workflows.json'
    cases = json.loads(labels.read_text())['cases']
    if args.database:
        cases = [{'name': 'custom', 'query': args.query, 'symbol': args.target}]
    results = []
    for case in cases:
        root = (args.cwd or args.database.parent) if args.database else Path('/tmp/graphician-heldout-' + case['name'])
        db = args.database.resolve() if args.database else Path(str(root) + '.db')
        for repeat in range(args.repeats):
            result = run(args.source, case, root, db, args.iterations, args.legacy)
            result.update(name=case['name'], repeat=repeat,
                          accuracy=accuracy(case, root, db) if not args.database else None)
            for tool in ('search_graph', 'context_pack', 'impact'):
                samples = [r['ms'] for r in result['rows'] if r['tool'] == tool and r['iteration'] > 0]
                result.setdefault('warm_median_ms', {})[tool] = statistics.median(samples) if samples else None
            results.append(result)
    args.output.write_text(json.dumps({'labels_sha256': hashlib.sha256(labels.read_bytes()).hexdigest(),
                                      'source_sha256': source_digest(args.source),
                                      'python': sys.version, 'cases': results}, indent=2) + '\n')


if __name__ == '__main__':
    main()
