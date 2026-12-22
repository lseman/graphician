"""One-shot tools reuse query projections without changing persistent workflows."""
from __future__ import annotations

import sqlite3

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli import response
from graphician.persistence.embeddings.local import DEFAULT_EMBEDDING_MODEL, semantic_embedding
from graphician.persistence.search_projection import SearchProjection
from graphician.persistence.store import GraphStore


def database(tmp_path, embeddings=False):
    path = str(tmp_path / 'tool-search.db')
    graph = Graph()
    ids = {}
    for index, name in enumerate(('unused', 'parseHTTP', 'CaféWorker', 'renew_lease', 'caller')):
        ids[name] = graph.add_node(Node.new(NodeKind.FUNCTION, f'file::app.py::{name}')
            .with_source('app.py', index * 5 + 1, index * 5 + 3)
            .with_source_text(f'def {name}():\n    """Renew expired leases before deadline."""\n    return {index}'))
    graph.add_edge(ids['caller'], ids['renew_lease'], Edge.extracted(EdgeKind.CALLS))
    with GraphStore(path) as store:
        store.save_graph(graph)
        # Non-contiguous SQLite IDs must preserve full-load canonical result IDs.
        store.conn.execute("DELETE FROM nodes WHERE name='unused'")
        store.conn.commit()
        store.rebuild_fts()
        if embeddings:
            store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
                node.qualified_name: semantic_embedding(node.source_text) for _, node in graph.nodes()
                if node.name != 'unused'})
    return path


@pytest.mark.parametrize('embeddings', [False, True])
def test_complete_tool_responses_match_full_graph_channels_and_guardrails(tmp_path, embeddings):
    path = database(tmp_path, embeddings)
    cases = [
        {'query': 'parseHTTP'}, {'query': 'parseHTTP', 'limit': 0},
        {'target': 'renew_lease'}, {'query': 'CaféWorker'}, {'query': 'renew expired leases'},
        {'query': 'prseHTP'}, {'query': '2'}, {'query': ''}, {'query': 'missing_xyz'},
        {'query': 'app', 'limit': 3, 'offset': 1, 'response_limit': 1},
        {'query': 'app', 'detail_level': 'minimal'},
        {'query': ' '.join(f'term{i}' for i in range(80))},
    ]
    for params in cases:
        assert response.tool_response(path, 'search', params) == response.tool_response_cached(path, 'search', params)


def test_one_shot_search_avoids_full_graph_and_closes_snapshot(tmp_path, monkeypatch):
    path = database(tmp_path)
    closed = []
    original_close = SearchProjection.close
    def close(view):
        original_close(view)
        closed.append(view)
    monkeypatch.setattr(SearchProjection, 'close', close)
    def unexpected_full_load(*args):
        raise AssertionError('one-shot search must not load graph edges')
    monkeypatch.setattr(GraphStore, 'load_graph', unexpected_full_load)
    result = response.tool_response(path, 'search', {'query': 'parseHTTP'})
    assert result['hits'][0]['name'] == 'parseHTTP'
    assert response._load_cached(path) is None
    assert len(closed) == 1
    with pytest.raises(sqlite3.ProgrammingError, match='closed'):
        closed[0]._snapshot.execute('SELECT 1')


def test_summary_requests_retain_real_graph_counts(tmp_path, monkeypatch):
    path = database(tmp_path)
    def unexpected_projection(*args):
        raise AssertionError('full graph summary must not use an edge-less query view')
    monkeypatch.setattr(GraphStore, 'load_query_graph', unexpected_projection)
    params = {'query': 'parseHTTP', 'include_graph_summary': True}
    result = response.tool_response(path, 'search', params)
    assert result == response.tool_response_cached(path, 'search', params)
    assert result['graph_summary']['node_count'] == 4
    assert result['graph_summary']['edge_count'] == 1


def test_persistent_search_context_and_traversal_avoid_full_graph(tmp_path, monkeypatch):
    path = database(tmp_path)
    def unexpected_load(*args):
        raise AssertionError('local MCP workflows must not load the full graph')
    monkeypatch.setattr(GraphStore, 'load_graph', unexpected_load)
    for query in ('renew_lease', 'parseHTTP'):
        assert response.tool_response_cached(path, 'search', {'query': query})['hits']
    context = response.tool_response_cached(path, 'context_pack', {'query': 'renew_lease'})
    assert context['context_pack']
    result = response.tool_response_cached(path, 'impact', {
        'target': 'file::app.py::renew_lease', 'direction': 'in'})
    assert any(n['qualified_name'] == 'file::app.py::caller' for n in result['impacted'])
    assert response._load_cached(path) is None


@pytest.mark.parametrize('operation', ['search', 'context_pack', 'impact', 'minimal_context', 'callers_of', 'callees_of'])
def test_projection_snapshot_closes_when_response_processing_fails(tmp_path, monkeypatch, operation):
    path = database(tmp_path)
    closed = []
    original_close = SearchProjection.close
    def close(view):
        original_close(view)
        closed.append(True)
    def fail(*args):
        raise RuntimeError('injected response failure')
    monkeypatch.setattr(SearchProjection, 'close', close)
    monkeypatch.setattr(response, '_apply_guardrails', fail)
    with pytest.raises(RuntimeError, match='injected response failure'):
        response.tool_response(path, operation, {'query': 'parseHTTP', 'target': 'file::app.py::parseHTTP'})
    assert closed == [True]


def test_one_shot_query_sees_new_publication(tmp_path):
    path = database(tmp_path)
    assert response.tool_response(path, 'search', {'query': 'parseHTTP'})['hits'][0]['name'] == 'parseHTTP'
    with GraphStore(path) as store:
        store.conn.execute("UPDATE nodes SET name='changed_marker', qualified_name='changed_marker' WHERE name='parseHTTP'")
        store.conn.commit()
    result = response.tool_response(path, 'search', {'query': 'changed_marker'})
    assert result['hits'][0]['qualified_name'] == 'changed_marker'
