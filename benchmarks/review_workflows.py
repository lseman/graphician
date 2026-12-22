"""Score frozen source-authored review tasks on two previously unused local distributions.

Run with: python -m benchmarks.review_workflows --output <report.json>
Requires versions/source hashes in heldout/review_workflows.json. Queries run only
once pins are verified. Subsequent executions are regression runs, not new blind trials.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from graphician.core.edge import EdgeKind
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli import response
from graphician.persistence.store import GraphStore


def digest(data):
    return hashlib.sha256(data).hexdigest()


def resolve(graph, path, suffix):
    matches = [(nid, node) for nid, node in graph.nodes()
               if node.source_uri == path and node.qualified_name.endswith('::' + suffix)]
    return matches[0] if len(matches) == 1 else None


def context_checks(case, root, endpoint, result, budget=1800):
    """Require source fidelity and charged records, not just expected words."""
    records = result.get('context_pack', [])
    fidelity = []
    for record in records:
        path = (root / record['source_uri']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            fidelity.append(False)
            continue
        lines = path.read_text().splitlines(keepends=True)
        original = ''.join(lines[record['line_start'] - 1:record['line_end']])
        content = record['content'].rstrip('\n')
        offset = original.find(content)
        fidelity.append(bool(content) and offset >= 0 and '\n' not in original[:offset]
                        and '\n' not in original[offset + len(content):].rstrip('\n'))
    relevant = [r for r in records if r.get('qualified_name') == endpoint]
    text = '\n'.join(r.get('content', '') for r in relevant)
    charges = [(len(json.dumps(r).encode()) + 3) // 4 for r in records]
    return {
        'no_error': 'error' not in result,
        'source_fidelity': bool(records) and all(fidelity),
        'budget': (bool(records) and sum(charges) == result.get('total_tokens')
                   and sum(charges) <= budget and charges == [r['token_count'] for r in records]),
        **{needle: needle in text for needle in case['source_contains']},
    }


def measure(operation):
    started = time.perf_counter()
    result = operation()
    return {"elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
            "response_bytes": len(json.dumps(result).encode()), "result": result}


def baseline_context():
    code = subprocess.check_output(
        ['git', 'show', 'HEAD:src/graphician/interfaces/cli/response/__init__.py'], text=True,
    )
    tree = ast.parse(code)
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_minimal_context')
    namespace = dict(vars(response))
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<baseline-context>', 'exec'), namespace)
    return namespace['_minimal_context'], digest(ast.unparse(function).encode())


def evaluate(labels, workspace):
    report = {"scope": "Deterministic evidence sufficiency checks, not autonomous agent task success",
              "projects": [], "cases": [], "relations": [], "context_comparison": [],
              "limitations": ["Two Python distributions only; no whole-graph recall claim",
                              "Callbacks are checked through source evidence, not invented concrete targets",
                              "Latency is in-process after indexing; RSS is cumulative process peak",
                              "The unchanged index is deliberately used for multi-file edits to verify old coordinates"]}
    baseline, baseline_hash = baseline_context()
    report['baseline_context_sha256'] = baseline_hash
    report['baseline_ref'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    graphs, databases, roots = {}, {}, {}
    for project in labels['projects']:
        name = project['package']
        spec = importlib.util.find_spec(name)
        if spec is None or spec.origin is None:
            raise RuntimeError(f'{name}: source distribution unavailable')
        source = Path(spec.origin).parent
        observed = {str(p.relative_to(source)): digest(p.read_bytes()) for p in sorted(source.rglob('*.py'))}
        if observed != project['source_hashes']:
            raise RuntimeError(f'{name}: pinned source mismatch; refusing to query')
        root = workspace / name
        shutil.copytree(source, root, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for args in [('init', '-q'), ('config', 'user.email', 'eval@example.test'),
                     ('config', 'user.name', 'Evaluation'), ('add', '.'), ('commit', '-qm', 'pinned source')]:
            subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)
        started = time.perf_counter()
        graph = ExtractionPipeline(LanguageRegistry(), processes=False).build(root)
        database = workspace / (name + '.db')
        with GraphStore(database) as store:
            store.save_graph(graph, project['source_hashes'])
            store.set_metadata('repository_root', str(root))
        graphs[name], databases[name], roots[name] = graph, str(database), root
        report['projects'].append({"package": name, "version": project['version'],
                                   "source_hashes": observed, "nodes": graph.node_count(),
                                   "edges": graph.edge_count(), "build_ms": (time.perf_counter()-started)*1000})
    for case in labels['cases']:
        name = case['project']
        graph, database = graphs[name], databases[name]
        if case['kind'] == 'ambiguous':
            row = measure(lambda database=database, case=case: response.tool_response_cached(database, 'minimal_context', {
                'target': case['query'], 'token_budget': 1800, 'no_hints': True}))
            result = row['result']
            passed = (result.get('resolution_method') == 'ranked_search'
                      and len(result.get('resolved_seeds', [])) >= case['minimum_seeds'])
            report['cases'].append({"id": case['id'], "passed": passed, **row})
            continue
        endpoint = resolve(graph, case['path'], case['symbol_suffix'])
        row = measure(lambda database=database, case=case: response.tool_response_cached(database, 'context_pack', {
            'query': case['query'], 'token_budget': 1800, 'no_hints': True}))
        checks = context_checks(case, roots[name], endpoint[1].qualified_name if endpoint else None, row['result'])
        report['cases'].append({"id": case['id'], "endpoint_unique": endpoint is not None,
                                "evidence_checks": checks,
                                "passed": endpoint is not None and all(checks.values()), **row})
        if endpoint:
            params = {'target': endpoint[1].qualified_name, 'token_budget': 1800}
            old = measure(lambda graph=graph, params=params: baseline(graph, params))
            new = measure(lambda graph=graph, params=params: response._minimal_context(graph, params))
            report['context_comparison'].append({"id": case['id'], "baseline": old, "current": new})
    for relation in labels['relations']:
        graph = graphs[relation['project']]
        caller = resolve(graph, relation['path'], relation['caller'])
        callee = resolve(graph, relation['path'], relation['callee'])
        found = bool(caller and callee and any(
            nid == callee[0] and edge.kind == EdgeKind.CALLS for nid, edge in graph.out_neighbors(caller[0])))
        report['relations'].append({**relation, 'endpoints_unique': bool(caller and callee),
                                    'observed': found,
                                    'passed': bool(caller and callee) and found == relation['expected']})
    edit_case = labels['multi_file_edit']
    project = edit_case['project']
    for edit in edit_case['edits']:
        path = roots[project] / edit['path']
        text = path.read_text()
        if text.count(edit['old']) != 1:
            raise RuntimeError('Edit precondition failed')
        path.write_text(text.replace(edit['old'], edit['new']))
    row = measure(lambda: response.tool_response_cached(databases[project], 'review_context', {
        'base': 'HEAD', 'token_budget': 1800, 'max_lines_per_file': 12, 'no_hints': True}))
    review = row['result']
    changed = review.get('analysis', {}).get('changed_symbols', [])
    expected = [resolve(graphs[project], edit['path'], edit['symbol_suffix']) for edit in edit_case['edits']]
    checks = {edit['symbol_suffix']: bool(endpoint and any(
        n['qualified_name'] == endpoint[1].qualified_name for n in changed))
        for edit, endpoint in zip(edit_case['edits'], expected, strict=True)}
    snippet_checks = {edit['path']: any(s['path'] == edit['path'] and 'review evaluation edit' in s['snippet']
                                      for s in review.get('snippets', [])) for edit in edit_case['edits']}
    report['multi_file_edit'] = {'checks': checks, 'snippet_checks': snippet_checks,
                                'passed': all(checks.values()) and all(snippet_checks.values()), **row}
    all_checks = [c['passed'] for c in report['cases'] + report['relations']] + [report['multi_file_edit']['passed']]
    try:
        status = Path('/proc/self/status').read_text()
        peak = int(next(line.split()[1] for line in status.splitlines() if line.startswith('VmHWM:')))
        rss_source = '/proc/self/status VmHWM'
    except (OSError, StopIteration):
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_source = 'getrusage cumulative high water (may include inherited peak)'
    report['summary'] = {'passed': sum(all_checks), 'total': len(all_checks),
                         'peak_rss_kib': peak, 'rss_source': rss_source}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--labels', type=Path, default=Path(__file__).parent / 'heldout/review_workflows.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    labels = json.loads(args.labels.read_text())
    with tempfile.TemporaryDirectory(prefix='graphician-review-eval-') as work:
        report = evaluate(labels, Path(work))
    report['labels_sha256'] = digest(args.labels.read_bytes())
    report['evaluator_sha256'] = digest(Path(__file__).read_bytes())
    source_root = Path(__file__).resolve().parents[1] / 'src'
    report['implementation_sha256'] = digest(b''.join(
        str(path.relative_to(source_root)).encode() + path.read_bytes() for path in sorted(source_root.rglob('*.py'))))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary']))


if __name__ == '__main__':
    main()
