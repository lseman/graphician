"""Behavioral regressions for real Git-backed review operations."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from graphician.analysis.changes.detection import _parse_diff
from graphician.analysis.changes.git_review import analyze_git_changes
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response
from graphician.interfaces.transport.mcp import GraphicianMCP
from graphician.persistence.store import GraphStore


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


@pytest.fixture
def review_repo(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()
    git(root, 'init', '-q')
    git(root, 'config', 'user.email', 'test@example.test')
    git(root, 'config', 'user.name', 'Test')
    text = 'def changed():\n    return 1\n\n\ndef caller():\n    return changed()\n'
    (root / 'app.py').write_text(text)
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'initial')
    graph = Graph()
    changed = graph.add_node(Node.new(NodeKind.FUNCTION, 'app::changed').with_source('app.py', 1, 2))
    caller = graph.add_node(Node.new(NodeKind.FUNCTION, 'app::caller').with_source('app.py', 5, 6))
    graph.add_edge(caller, changed, Edge.extracted(EdgeKind.CALLS))
    flow = graph.add_node(Node.new(NodeKind.FLOW, 'flow::caller'))
    graph.add_edge(changed, flow, Edge.extracted(EdgeKind.MEMBER_OF))
    database = tmp_path / 'review.db'
    with GraphStore(database) as store:
        store.save_graph(graph, {'app.py': hashlib.sha256(text.encode()).hexdigest()})
        store.set_metadata('repository_root', str(root))
    return root, database


def call(database, operation='detect_changes', **params):
    return tool_response(str(database), operation, {'base': 'HEAD', 'no_hints': True, **params})


def test_multi_hunk_ranges_deletions_and_quoted_paths():
    patch = '''diff --git "a/a\\303\\251.py" "b/a\\303\\251.py"
--- "a/a\\303\\251.py"
+++ "b/a\\303\\251.py"
@@ -2 +2 @@
-old
+new
@@ -100,2 +100,0 @@
-before
-after
'''
    hunks = _parse_diff(patch)
    assert len(hunks) == 2
    assert [h.file_path for h in hunks] == ['aé.py', 'aé.py']
    assert (hunks[0].line_start, hunks[0].line_end) == (2, 2)
    assert (hunks[1].old_line_start, hunks[1].old_line_end, hunks[1].new_count) == (100, 101, 0)
    assert '-old' not in hunks[1].content


def test_real_changes_map_symbols_callers_flows_and_preserve_transport_parity(review_repo, monkeypatch, tmp_path):
    root, db = review_repo
    (root / 'app.py').write_text((root / 'app.py').read_text().replace('return 1', 'return 2'))
    monkeypatch.chdir(tmp_path)
    result = call(db)
    assert result['analysis_state'] == 'complete'
    assert [s['qualified_name'] for s in result['changed_symbols']] == ['app::changed']
    assert [s['qualified_name'] for s in result['impacted']] == ['app::caller']
    assert result['affected_flows']['hits'][0]['qualified_name'] == 'flow::caller'
    assert result['test_coverage']['missing_count'] == 1
    mcp = GraphicianMCP(str(db))
    assert mcp._dispatch_tool('detect_changes', {'base': 'HEAD', 'no_hints': True}) == result
    assert call(db, 'risk')['hits'][0]['qualified_name'] == 'app::changed'
    assert call(db, 'affected_flows')['hits'][0]['qualified_name'] == 'flow::caller'
    review = call(db, 'review_context', token_budget=600, max_lines_per_file=2)
    assert 'return 2' in review['snippets'][0]['snippet']
    assert review['used_tokens'] <= 600
    assert call(db, 'blast_radius')['impacted'][0]['qualified_name'] == 'app::caller'


def test_clean_invalid_missing_and_stale_are_distinct(review_repo, tmp_path):
    root, db = review_repo
    assert call(db)['analysis_state'] == 'clean'
    invalid = call(db, base='does-not-exist')
    assert invalid['analysis_state'] == 'unavailable' and invalid['risk'] == 'unknown'
    assert 'error' in invalid
    missing = call(tmp_path / 'empty.db')
    assert missing['analysis_state'] == 'unavailable' and missing['risk_score'] is None
    # Neither endpoint matches the saved source hash.
    (root / 'app.py').write_text('def changed():\n    return 2\n')
    git(root, 'commit', '-am', 'second')
    (root / 'app.py').write_text('def changed():\n    return 3\n')
    stale = call(db)
    assert stale['analysis_state'] == 'partial'
    assert stale['risk'] == 'unknown' and stale['unverified_files'] == ['app.py']


def test_deleted_symbol_maps_old_snapshot_and_rename_only_is_visible(review_repo):
    root, db = review_repo
    (root / 'app.py').unlink()
    result = call(db)
    assert result['analysis_state'] == 'complete'
    assert {n['qualified_name'] for n in result['changed_symbols']} == {'app::changed', 'app::caller'}
    git(root, 'checkout', '--', 'app.py')
    git(root, 'mv', 'app.py', 'renamed file.py')
    result = call(db)
    assert result['changed_files'] == ['renamed file.py']
    assert result['changed_ranges'][0]['change_type'] == 'renamed'
    assert result['changed_symbols_count'] == 2


def test_modes_define_staged_unstaged_untracked_and_committed(review_repo):
    root, db = review_repo
    path = root / 'app.py'
    original = path.read_text()
    path.write_text(original.replace('return 1', 'return 2'))
    assert call(db, mode='staged')['analysis_state'] == 'clean'
    assert call(db, mode='unstaged')['changed_files'] == ['app.py']
    git(root, 'add', 'app.py')
    assert call(db, mode='unstaged')['analysis_state'] == 'clean'
    assert call(db, mode='staged')['changed_files'] == ['app.py']
    (root / 'new.py').write_text('def new(): pass\n')
    assert call(db)['changed_files'] == ['app.py', 'new.py']
    assert call(db, mode='committed')['analysis_state'] == 'clean'
    git(root, 'commit', '-qm', 'change')
    assert call(db, mode='committed', base='HEAD~1')['changed_files'] == ['app.py']


def test_explicit_patch_and_oversized_snippet_obey_budget(review_repo):
    root, db = review_repo
    (root / 'app.py').write_text('def changed():\n    return "' + 'é' * 10000 + '"\n')
    patch = git(root, 'diff', '--unified=0', 'HEAD')
    for budget in (0, 50, 300, 600):
        review = call(db, 'review_context', diff=patch, token_budget=budget)
        measured = sum((len(json.dumps(n).encode()) + 3) // 4 for n in review['snippets'])
        assert measured == review['used_tokens'] <= budget
    assert 'token_budget' in call(db, 'review_context', token_budget=-1)['error']


def test_stdio_review_errors_are_errors_and_success_contains_changes(review_repo, tmp_path):
    root, db = review_repo
    (root / 'app.py').write_text((root / 'app.py').read_text().replace('return 1', 'return 2'))
    messages = [{'jsonrpc': '2.0', 'id': i, 'method': 'tools/call', 'params': {
        'name': 'detect_changes', 'arguments': {'base': base}}}
        for i, base in enumerate(('HEAD', 'bad-ref'), 1)]
    result = subprocess.run([sys.executable, '-m', 'graphician', '--db', str(db), 'mcp-server'],
        cwd=tmp_path, env={**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')},
        input='\n'.join(map(json.dumps, messages))+'\n', capture_output=True, text=True, timeout=20, check=True)
    replies = [json.loads(line)['result'] for line in result.stdout.splitlines()]
    assert replies[0]['isError'] is False
    assert json.loads(replies[0]['content'][0]['text'])['changed_symbols'][0]['qualified_name'] == 'app::changed'
    assert replies[1]['isError'] is True


def test_insertion_inside_symbol_and_indexed_subdirectory(review_repo):
    root, db = review_repo
    path = root / 'app.py'
    path.write_text(path.read_text().replace('def changed():\n', 'def changed():\n    inserted = 0\n'))
    result = call(db)
    assert [s['qualified_name'] for s in result['changed_symbols']] == ['app::changed']
    assert result['mapping_snapshots'][0]['coordinates'] == 'old'
    # Git endpoints are interpreted relative to the indexed package, even when
    # that package is a subdirectory of the surrounding repository.
    package = root / 'package'
    package.mkdir()
    git(root, 'checkout', '--', 'app.py')
    git(root, 'mv', 'app.py', 'package/app.py')
    git(root, 'commit', '-qm', 'move package')
    with GraphStore(db) as store:
        store.set_metadata('repository_root', str(package))
    path = package / 'app.py'
    path.write_text(path.read_text().replace('return 1', 'return 2'))
    result = call(db)
    assert result['changed_files'] == ['app.py']
    assert result['analysis_state'] == 'complete'


def test_well_tested_symbols_report_a_count_and_a_sample(tmp_path):
    source = "def run():\n    return 1\n"
    (tmp_path / "app.py").write_text(source)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "commit", "-qm", "first"], check=True)
    graph = Graph()
    run = graph.add_node(Node.new(NodeKind.FUNCTION, "app::run").with_source("app.py", 1, 2))
    for index in range(25):
        test = graph.add_node(Node.new(NodeKind.FUNCTION, f"tests::test_{index}"))
        graph.add_edge(run, test, Edge.extracted(EdgeKind.TESTED_BY))
    (tmp_path / "app.py").write_text(source.replace("1", "2"))
    coverage = analyze_git_changes(graph, "HEAD", repo_root=tmp_path)["test_coverage"]
    assert (coverage["covered_count"], coverage["missing_count"]) == (1, 0)
    assert coverage["covered"][0]["test_count"] == 25
    assert len(coverage["covered"][0]["tests"]) == 10
