"""Deadline, generation, options, and worker equivalence for bridge detection."""
import json
import subprocess
from itertools import pairwise
from types import SimpleNamespace

from graphician.analysis.communities.bounded import bounded_communities
from graphician.analysis.communities.core import CommunityOptions
from graphician.analysis.communities.leiden import leiden_with_options
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.analysis import bridge_nodes_json


def sample():
    graph = Graph()
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, str(i))) for i in range(6)]
    for a, b in [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)]:
        graph.add_edge(ids[a], ids[b], Edge.extracted(EdgeKind.CALLS))
    return graph


def test_worker_matches_direct_partition_and_cache_invalidates():
    graph = sample()
    expected = leiden_with_options(graph, CommunityOptions())
    labels, state = bounded_communities(graph)
    assert state['analysis_state'] == 'complete'
    def partition(mapping):
        return {frozenset(n for n, c in mapping.items() if c == label) for label in mapping.values()}
    assert partition(labels) == partition(expected)
    assert bounded_communities(graph)[1]['cache_hit'] is True
    # Returned partitions cannot mutate cached results.
    labels.clear()
    assert partition(bounded_communities(graph)[0]) == partition(expected)
    graph.add_node(Node.new(NodeKind.FUNCTION, 'new'))
    assert bounded_communities(graph)[1]['cache_hit'] is False


def test_options_and_edge_mutation_invalidate_cache(monkeypatch):
    graph = sample()
    calls = []
    def worker(*args, **kwargs):
        data = json.loads(kwargs['input'])
        calls.append(data)
        return SimpleNamespace(returncode=0, stdout=json.dumps([(n, 0) for n in data['nodes']]))
    monkeypatch.setattr('graphician.analysis.communities.bounded.subprocess.run', worker)
    bounded_communities(graph)
    bounded_communities(graph)
    assert len(calls) == 1
    bounded_communities(graph, options=CommunityOptions(resolution=2))
    assert len(calls) == 2
    next(graph.edges())[3].kind = EdgeKind.IMPORTS
    bounded_communities(graph)
    assert len(calls) == 3


def test_timeout_and_worker_failure_are_explicit_and_not_cached(monkeypatch):
    graph = sample()
    calls = []
    def timeout(*args, **kwargs):
        calls.append(kwargs['timeout'])
        raise subprocess.TimeoutExpired('worker', kwargs['timeout'])
    monkeypatch.setattr('graphician.analysis.communities.bounded.subprocess.run', timeout)
    for _ in range(2):
        result = bridge_nodes_json(graph, timeout_ms=50)
        assert result['analysis_state'] == 'timeout'
        assert result['complete'] is False and result['total'] is None
        assert 'error' in result
    assert len(calls) == 2 and all(0 < t <= .05 for t in calls)
    monkeypatch.setattr('graphician.analysis.communities.bounded.subprocess.run',
                        lambda *a, **k: SimpleNamespace(returncode=1, stderr='failure'))
    assert bridge_nodes_json(graph)['analysis_state'] == 'unavailable'


def test_deadline_kills_a_blocked_worker(tmp_path, monkeypatch):
    import os
    import sys

    import pytest

    pid_file = tmp_path / 'worker.pid'
    actual_run = subprocess.run
    def blocked_worker(*args, **kwargs):
        program = ("import os,time; from pathlib import Path; "
                   f"Path({str(pid_file)!r}).write_text(str(os.getpid())); time.sleep(60)")
        return actual_run([sys.executable, '-c', program], **kwargs)
    monkeypatch.setattr('graphician.analysis.communities.bounded.subprocess.run', blocked_worker)
    result = bridge_nodes_json(sample(), timeout_ms=300)
    assert result['analysis_state'] == 'timeout'
    assert pid_file.exists()
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_file.read_text()), 0)


def test_published_database_does_not_reuse_previous_generation(tmp_path):
    from graphician.interfaces.cli.response import tool_response_cached
    from graphician.persistence.store import GraphStore

    database = str(tmp_path / 'communities.db')
    with GraphStore(database) as store:
        store.save_graph(sample())
    first = tool_response_cached(database, 'bridge_nodes', {'no_hints': True})
    assert first['analysis_state'] == 'complete'
    assert tool_response_cached(database, 'bridge_nodes', {})['cache_hit'] is True
    with GraphStore(database) as store:
        store.save_graph(Graph())
    latest = tool_response_cached(database, 'bridge_nodes', {'no_hints': True})
    assert latest['cache_hit'] is False and latest['total'] == 0


def test_worker_uses_native_primitives_without_building_python_graph(monkeypatch, capsys):
    import io
    import sys

    from graphician.analysis.communities import worker

    payload = {'nodes': [4, 19, 57, 99], 'edges': [
        [4, 19, 'calls', 'extracted', 1.0],
        [19, 4, 'calls', 'inferred', .8],
        [57, 99, 'imports', 'ambiguous', 0.0],
    ], 'options': {}}
    expected = worker.community_detection_leiden_from_native(
        worker.NativeGraph(payload['nodes'], list(map(tuple, payload['edges']))), worker.NativeCommunityOptions())
    def unexpected_graph(*args, **kwargs):
        raise AssertionError('primitive native worker must not reconstruct a Python Graph')
    monkeypatch.setattr(worker, 'Graph', unexpected_graph, raising=False)
    monkeypatch.setattr(sys, 'stdin', io.StringIO(json.dumps(payload)))
    worker.main()
    observed = dict(json.loads(capsys.readouterr().out))
    def groups(labels):
        return {frozenset(n for n, c in labels.items() if c == label) for label in labels.values()}
    assert set(observed) == set(payload['nodes'])
    assert groups(observed) == groups(expected)


def test_bridge_rankings_exclude_unresolved_calls_but_keep_real_symbols(monkeypatch):
    from graphician.analysis.communities import bounded, find_bridge_nodes
    from graphician.analysis.scoring import bridge_scores

    graph = Graph()
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, name))
           for name in ("app::a", "call::get", "app::get", "app::b")]
    for src, dst in pairwise(ids):
        graph.add_edge(src, dst, Edge.extracted(EdgeKind.CALLS))
    labels = {nid: i // 2 for i, nid in enumerate(ids)}
    monkeypatch.setattr(bounded, "bounded_communities", lambda *args, **kwargs: (labels, {}))

    result = bridge_nodes_json(graph, limit=1)
    assert result["total"] == 1
    assert result["hits"][0]["qualified_name"] == "app::get"
    assert result["hits"][0]["communities"] == 2
    assert [n["qualified_name"] for n in find_bridge_nodes(graph)["bridge_nodes"]] == ["app::get"]
    assert ids[1] not in {row.node for row in bridge_scores(graph, labels)}
