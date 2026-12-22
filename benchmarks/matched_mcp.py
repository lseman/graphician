"""Compare persistent MCP search/source/impact tasks on one frozen source corpus.

Prepared indexes and pinned commands are required. This compares common task
checks, not identical response contracts or autonomous agent behavior. CodeGraph
uses direct stdio with its watcher/daemon disabled; Graphician uses its normal
stdio server and cached graph. All errors and failed checks remain in the report.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

from benchmarks.mcp_workflows import Client

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def labels_from_manifest(manifest):
    files = manifest['stdlib_python']['files']
    cases = []
    for path, symbol, caller_path, caller in [
        ('urllib/parse.py', '_splitparams', 'urllib/parse.py', 'urlparse'),
        ('urllib/parse.py', '_check_bracketed_host', 'urllib/parse.py', '_check_bracketed_netloc'),
        ('email/__init__.py', 'message_from_string', 'urllib/request.py', 'noheaders'),
    ]:
        functions = [n for n in ast.walk(ast.parse(files[path])) if isinstance(n, ast.FunctionDef) and n.name == symbol]
        if len(functions) != 1:
            raise ValueError('Label endpoint must be uniquely source-authored')
        target = functions[0]
        caller_nodes = [n for n in ast.walk(ast.parse(files[caller_path]))
                        if isinstance(n, ast.FunctionDef) and n.name == caller]
        if len(caller_nodes) != 1:
            raise ValueError('Caller label must be unique')
        if not any(isinstance(n, ast.Call) and (
            (isinstance(n.func, ast.Name) and n.func.id == symbol)
            or (isinstance(n.func, ast.Attribute) and n.func.attr == symbol))
            for n in ast.walk(caller_nodes[0])):
            raise ValueError('Source does not contain the labeled call')
        cases.append({'file': path, 'symbol': symbol, 'line': target.lineno,
                      'end_line': target.end_lineno, 'source': ast.get_source_segment(files[path], target),
                      'source_sha256': hashlib.sha256(files[path].encode()).hexdigest(),
                      'caller_file': caller_path, 'caller': caller})
    return cases


def payload(response):
    if 'error' in response or response.get('result', {}).get('isError'):
        return None
    content = response.get('result', {}).get('content', [])
    text = '\n'.join(item.get('text', '') for item in content if item.get('type') == 'text')
    try:
        decoded = json.loads(text)
    except ValueError:
        return {'text': text}
    return None if isinstance(decoded, dict) and 'error' in decoded else decoded


def check_graphician(case, responses, root):
    search, source, impact = map(payload, responses)
    if any(value is None for value in (search, source, impact)):
        return {'protocol_success': False}
    records = source.get('context_pack', [])
    candidates = [r for r in records if r.get('name') == case['symbol'] and r.get('source_uri') == case['file']]
    fidelity = []
    for record in records:
        path = (root / record['source_uri']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            fidelity.append(False)
            continue
        lines = path.read_text().splitlines(keepends=True)
        original = ''.join(lines[record['line_start'] - 1:record['line_end']])
        content = record.get('content', '').rstrip('\n')
        offset = original.find(content)
        fidelity.append(bool(content) and offset >= 0 and '\n' not in original[:offset]
                        and '\n' not in original[offset+len(content):].rstrip('\n'))
    return {
        'protocol_success': True,
        'search_target': any(r.get('name') == case['symbol'] and r.get('source_uri') == case['file']
                             for r in search.get('hits', [])),
        'source_target': any(case['source'] in r.get('content', '') for r in candidates),
        'source_fidelity': bool(records) and all(fidelity),
        'known_caller': any(r.get('qualified_name', '').endswith('::'+case['caller'])
                           and r.get('source_uri') == case['caller_file'] for r in impact.get('impacted', [])),
    }


def check_codegraph(case, responses, root):
    values = list(map(payload, responses))
    if any(value is None for value in values):
        return {'protocol_success': False}
    search, source, impact = [value.get('text', '') for value in values]
    matches = re.findall(r'^([0-9]+)\t(.*)$', source, re.MULTILINE)
    original = (root / case['file']).read_text().splitlines()
    fidelity = bool(matches) and all(0 < int(line) <= len(original) and original[int(line)-1] == text
                                     for line, text in matches)
    unnumbered = '\n'.join(text for _, text in matches)
    section = re.search(r'\*\*'+re.escape(case['caller_file'])+r':\*\*\n(.*?)(?=\n\n|\Z)', impact, re.DOTALL)
    return {
        'protocol_success': True,
        'search_target': '**'+case['symbol']+'**' in search and f"{case['file']}:{case['line']}" in search,
        'source_target': case['source'] in unnumbered,
        'source_fidelity': fidelity,
        'known_caller': bool(section and re.search(r'\b'+re.escape(case['caller'])+r':[0-9]+', section[1])),
    }


def run(tool, repetition, cases, args):
    if tool == 'graphician':
        root, database = args.graphician_root, args.graphician_db
        command = [sys.executable, '-m', 'graphician', '--db', str(database), 'mcp-server']
        env = {}
    else:
        root, database = args.codegraph_root, args.codegraph_root/'.codegraph/codegraph.db'
        command = [str(args.node), str(args.codegraph_cli), 'serve', '--mcp', '--path', str(root), '--no-watch', '--no-telemetry']
        env = {'CODEGRAPH_NO_DAEMON': '1', 'CODEGRAPH_NO_WATCH': '1', 'CODEGRAPH_TELEMETRY': '0',
               'CODEGRAPH_MCP_TOOLS': 'search,node,impact'}
    started = time.perf_counter()
    client = Client(args.graphician_source, database, root, command=command, environment=env)
    rows, workflows = [], []
    try:
        initialize, _, _ = client.request('initialize', {
            'protocolVersion': '2024-11-05', 'capabilities': {},
            'clientInfo': {'name': 'graphician-matched-benchmark', 'version': '1'}})
        if 'error' in initialize:
            raise RuntimeError(initialize)
        client.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        listing, _, _ = client.request('tools/list')
        ready_ms = (time.perf_counter()-started)*1000
        for iteration in range(args.iterations):
            for case in cases:
                if tool == 'graphician':
                    calls = [('search_graph', {'query': case['symbol'], 'limit': 10}),
                             ('context_pack', {'query': case['symbol'], 'token_budget': 1200}),
                             ('impact_analysis', {'target': 'file::'+case['file']+'::'+case['symbol'], 'direction': 'in', 'max_hops': 2})]
                else:
                    calls = [('codegraph_search', {'query': case['symbol'], 'limit': 10}),
                             ('codegraph_node', {'symbol': case['symbol'], 'file': case['file'], 'includeCode': True}),
                             ('codegraph_impact', {'symbol': case['symbol'], 'file': case['file'], 'depth': 2})]
                responses, elapsed = [], []
                for role, (name, arguments) in zip(('search', 'source', 'impact'), calls, strict=True):
                    response, ms, size = client.request('tools/call', {'name': name, 'arguments': arguments})
                    responses.append(response)
                    elapsed.append(ms)
                    rows.append({'iteration': iteration, 'symbol': case['symbol'], 'role': role,
                                 'tool': name, 'arguments': arguments, 'ms': ms, 'bytes': size, 'response': response})
                checks = (check_graphician if tool == 'graphician' else check_codegraph)(case, responses, root)
                workflows.append({'iteration': iteration, 'symbol': case['symbol'], 'checks': checks,
                                  'valid': all(checks.values()), 'request_sum_ms': sum(elapsed)})
        return {'tool': tool, 'repetition': repetition, 'command': command, 'environment': env,
                'ready_ms': ready_ms, 'advertised_tools': [t['name'] for t in listing['result']['tools']],
                'rows': rows, 'workflows': workflows, 'peak_rss_kib': client.peak_rss_kib,
                'unsolicited': client.unsolicited}
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--graphician-source', type=Path, default=ROOT/'src')
    parser.add_argument('--graphician-root', type=Path, required=True)
    parser.add_argument('--graphician-db', type=Path, required=True)
    parser.add_argument('--codegraph-root', type=Path, required=True)
    parser.add_argument('--codegraph-cli', type=Path, required=True)
    parser.add_argument('--node', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--iterations', type=int, default=4)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    for root in (args.graphician_root, args.codegraph_root):
        for path, text in manifest['stdlib_python']['files'].items():
            if (root/path).read_bytes() != text.encode():
                raise ValueError('Source mismatch: '+str(root/path))
    cases = labels_from_manifest(manifest)
    report = {'graphician_source': str(args.graphician_source.resolve()), 'cases': cases, 'runs': [], 'manifest_sha256': digest(args.manifest),
              'graphician_db_sha256': digest(args.graphician_db),
              'codegraph_cli_sha256': digest(args.codegraph_cli),
              'codegraph_commit': subprocess.check_output(['git','-C',str(args.codegraph_cli.parents[2]),'rev-parse','HEAD'],text=True).strip(),
              'node_version': subprocess.check_output([str(args.node),'--version'],text=True).strip(),
              'limitations': ['Three deterministic Python evidence tasks, not autonomous agent success or overall recall',
                              'Node source with a trail and budgeted context packs have different output contracts',
                              'Prepared indexes, warm OS caches, direct stdio; watchers/daemon disabled for CodeGraph',
                              'Handshake and first workflow separated from warm request timings',
                              'Failed checks remain in raw runs and are excluded from successful workflow medians']}
    for repetition in range(args.repeats):
        order = ('graphician','codegraph') if repetition % 2 == 0 else ('codegraph','graphician')
        for tool in order:
            report['runs'].append(run(tool,repetition,cases,args))
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps(report,indent=2)+'\n')
    summaries = {}
    for tool in ('graphician','codegraph'):
        runs = [r for r in report['runs'] if r['tool']==tool]
        workflows = [w for r in runs for w in r['workflows']]
        summary = {'valid_workflows': sum(w['valid'] for w in workflows), 'total_workflows':len(workflows),
                   'ready_median_ms':statistics.median(r['ready_ms'] for r in runs),
                   'peak_rss_median_kib':statistics.median(r['peak_rss_kib'] for r in runs)}
        first = [r['workflows'][0]['request_sum_ms'] for r in runs if r['workflows'][0]['valid']]
        summary['first_workflow_ms'] = statistics.median(first) if first else None
        for case in cases:
            warm = [w['request_sum_ms'] for w in workflows if w['valid'] and w['iteration']>0 and w['symbol']==case['symbol']]
            summary[case['symbol']+'_warm_ms'] = statistics.median(warm) if warm else None
        summaries[tool] = summary
    report['summary'] = summaries
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summaries))


if __name__ == '__main__':
    main()
