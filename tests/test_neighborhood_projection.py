"""Local MCP reads preserve canonical graph results and snapshot isolation."""

import pytest

from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli import response
from graphician.persistence.search_projection import NeighborhoodProjection
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload


@pytest.fixture
def database(tmp_path):
    path = tmp_path / 'neighborhood.db'
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, 'unused'))
    ids = {}
    for index, name in enumerate(('target', 'caller', 'helper')):
        ids[name] = graph.add_node(Node.new(NodeKind.FUNCTION, f'file::app.py::{name}')
            .with_source('app.py', index * 4 + 1, index * 4 + 2)
            .with_source_text(f'def {name}():\n    return "renew expired leases"\n'))
    for source, target, edge in (
        ('caller', 'target', Edge.extracted(EdgeKind.CALLS)),
        ('caller', 'target', Edge.inferred(EdgeKind.CALLS, .7).with_property('evidence', {'items': [1]})),
        ('target', 'target', Edge.extracted(EdgeKind.CALLS)),
        ('target', 'helper', Edge.ambiguous(EdgeKind.CALLS)),
        ('helper', 'target', Edge.extracted(EdgeKind.TESTED_BY)),
    ):
        graph.add_edge(ids[source], ids[target], edge)
    with GraphStore(path) as store:
        store.save_graph(graph)
        store.conn.execute("DELETE FROM nodes WHERE name='unused'")
        store.conn.commit()
    return path


def test_neighborhood_view_preserves_ids_order_parallel_edges_and_loops(database):
    with GraphStore(database) as store:
        full = store.load_graph()
        view = store.load_query_graph('target', with_edges=True)
        assert isinstance(view, NeighborhoodProjection)
        try:
            for nid, node in full.nodes():
                assert view.find_by_qname(node.qualified_name) == nid
                assert list(view.in_neighbors(nid)) == list(full.in_neighbors(nid))
                assert list(view.out_neighbors(nid)) == list(full.out_neighbors(nid))
            assert list(view.edges()) == list(full.edges())
            assert view.edge_count() == full.edge_count()
            assert graph_to_payload(view) == graph_to_payload(full)
        finally:
            view.close()


@pytest.mark.parametrize('operation,params', [
    ('search', {'query': 'target'}),
    ('minimal_context', {'target': 'file::app.py::target', 'include_source': True, 'include_evidence': True}),
    ('minimal_context', {'target': 'target', 'max_hops': 1}),
    ('minimal_context', {'target': 'renew expired leases', 'token_budget': 500}),
    ('callers_of', {'target': 'target'}),
    ('callees_of', {'target': 'target'}),
    ('context_pack', {'query': 'target', 'token_budget': 1200}),
    ('context_pack', {'query': 'renew expired leases', 'token_budget': 800}),
    ('context_pack', {'query': 'targt', 'token_budget': 0}),
    ('impact', {'target': 'file::app.py::target', 'direction': 'in', 'max_hops': 2}),
    ('impact', {'target': 'target', 'direction': 'both', 'max_hops': 3, 'response_limit': 1}),
    ('impact', {'target': 'file::app.py::target', 'direction': 'out', 'max_hops': 0}),
    ('impact', {'target': 'missing'}),
])
def test_complete_responses_match_full_cached_graph(database, monkeypatch, operation, params):
    with GraphStore(database) as store:
        full = store.load_graph()
    with monkeypatch.context() as forced:
        forced.setattr(response, '_load_cached', lambda path: full)
        expected = response.tool_response_cached(str(database), operation, params)
    monkeypatch.setattr(response, '_load_cached', lambda path: None)
    actual = response.tool_response_cached(str(database), operation, params)
    assert actual == expected


def test_snapshot_keeps_sources_and_edges_from_same_generation(database):
    with GraphStore(database) as reader, GraphStore(database) as writer:
        old = reader.load_query_graph('target', with_edges=True)
        try:
            target = old.find_by_qname('file::app.py::target')
            writer.conn.execute("UPDATE nodes SET source_text='changed' WHERE name='target'")
            writer.conn.execute("DELETE FROM edges WHERE conf_class='inferred'")
            writer.conn.commit()
            assert old.node(target).source_text != 'changed'
            assert any(edge.confidence == Confidence.INFERRED for _, edge in old.in_neighbors(target))
            fresh = reader.load_query_graph('target', with_edges=True)
            try:
                assert fresh.node(target).source_text == 'changed'
                assert all(edge.confidence != Confidence.INFERRED for _, edge in fresh.in_neighbors(target))
            finally:
                fresh.close()
        finally:
            old.close()


def test_uncommitted_write_and_large_query_retain_edges(database):
    with GraphStore(database) as store:
        store.conn.execute("DELETE FROM edges WHERE conf_class='ambiguous'")
        graph = store.load_query_graph('target', with_edges=True)
        assert graph.edge_count() == 4
        store.conn.rollback()
        query = ' '.join(f'term{i}' for i in range(100))
        assert store.load_query_graph(query, with_edges=True).edge_count() == 5


def test_cached_candidates_do_not_retain_sources_edges_or_mutated_nodes(database):
    with GraphStore(database) as store:
        first = store.load_query_graph('target', with_edges=True)
        first.for_query('target')
        nid = first.find_by_qname('file::app.py::target')
        first.node(nid).source_text = 'local mutation'
        first.close()
        # Source/edge edits need not rebuild lexical fields, but must remain live.
        generation = store.get_metadata('search_projection_generation')
        store.conn.execute("UPDATE nodes SET source_text='published body' WHERE name='target'")
        store.conn.execute("DELETE FROM edges WHERE conf_class='ambiguous'")
        store.conn.commit()
        fresh = store.load_query_graph('target', with_edges=True)
        try:
            assert store.get_metadata('search_projection_generation') == generation
            assert fresh.node(nid).source_text == 'published body'
            assert fresh.edge_count() == 4
        finally:
            fresh.close()


def test_candidate_cache_is_bounded_and_skips_large_candidate_sets(database, monkeypatch):
    from collections import OrderedDict

    from graphician.persistence import search_projection

    monkeypatch.setattr(search_projection, '_candidate_cache', OrderedDict())
    monkeypatch.setattr(search_projection, '_CANDIDATE_CACHE_SIZE', 2)
    with GraphStore(database) as store:
        for query in ('target', 'caller', 'helper'):
            store.load_query_graph(query).close()
        assert [key[2] for key in search_projection._candidate_cache] == ['caller', 'helper']
        monkeypatch.setattr(search_projection, '_MAX_CACHED_CANDIDATES', 0)
        store.load_query_graph('file').close()
        assert [key[2] for key in search_projection._candidate_cache] == ['caller', 'helper']


def test_graph_wide_request_still_reuses_full_graph_for_later_queries(database, monkeypatch):
    loads = []
    original = GraphStore.load_graph

    def counted(store):
        loads.append(True)
        return original(store)

    monkeypatch.setattr(GraphStore, 'load_graph', counted)
    assert response.tool_response_cached(str(database), 'status', {})['nodes'] == 3
    for operation, params in [('search', {'query': 'target'}), ('context_pack', {'query': 'target'}),
                              ('impact', {'target': 'target'})]:
        response.tool_response_cached(str(database), operation, params)
    assert len(loads) == 1


def test_exact_name_and_neighborhood_resolution_does_not_scan_all_nodes(database, monkeypatch):
    from graphician.persistence.search_projection import SearchProjection

    def unexpected_scan(*args):
        raise AssertionError('exact symbol resolution must not hydrate every node')

    monkeypatch.setattr(SearchProjection, 'nodes', unexpected_scan)
    monkeypatch.setattr(SearchProjection, '_candidates', unexpected_scan)
    monkeypatch.setattr(GraphStore, 'load_graph', unexpected_scan)
    for operation in ('minimal_context', 'callers_of', 'callees_of', 'impact'):
        result = response.tool_response_cached(str(database), operation, {'target': 'target'})
        assert 'error' not in result


def test_duplicate_bare_names_stay_ambiguous(database):
    from graphician.interfaces.cli.response.context import _resolve_node

    with GraphStore(database) as store:
        full = store.load_graph()
        full.add_node(Node.new(NodeKind.FUNCTION, 'file::other.py::target').with_source('other.py', 1, 2))
        store.save_graph(full)
        view = store.load_query_graph('target', with_edges=True)
        try:
            assert len(view.find_by_name('target')) == 2
            assert view.find_by_name('target') == full.find_by_name('target')
            assert _resolve_node(view, 'target') is None
        finally:
            view.close()


def test_content_index_reuse_and_snapshot_isolation(database):
    from contextlib import ExitStack

    from graphician.analysis.search.content import content_search

    with GraphStore(database) as store, ExitStack() as stack:
        def view(query):
            graph = store.load_query_graph(query, with_edges=True)
            stack.callback(graph.close)
            return graph

        old = view("renew")
        assert content_search(old, "renew")
        same = view("leases")
        assert content_search(same, "leases")
        assert same._full is None  # The second query avoided materializing all nodes.

        store.conn.execute("UPDATE nodes SET source_text='replacement'")
        store.conn.commit()
        fresh = view("replacement")
        assert content_search(fresh, "replacement")
        assert not content_search(fresh, "renew")
        assert content_search(old, "renew")
        assert not content_search(old, "replacement")

        store.conn.execute("""UPDATE nodes SET properties='{"leading_comments":"annotation"}'""")
        store.conn.commit()
        assert content_search(view("annotation"), "annotation")
        assert not content_search(fresh, "annotation")


def test_content_delta_matches_rebuild_and_falls_back_after_journal_rollover(database):
    from contextlib import closing

    from graphician.analysis.search.content import content_search

    with GraphStore(database) as store:
        def check(query, incremental):
            with closing(store.load_query_graph(query, with_edges=True)) as view:
                assert content_search(view, query) == content_search(store.load_graph(), query)
                assert (view._full is None) == incremental

        check("expired leases", False)
        store.conn.execute("UPDATE nodes SET source_text='expired expired' WHERE name='target'")
        store.conn.execute("""UPDATE nodes SET properties='{"_stub":true}' WHERE name='helper'""")
        store.conn.commit()
        check("expired leases", True)
        store.conn.executemany("UPDATE nodes SET source_text=? WHERE name='target'",
                               [(f"renewal {i}",) for i in range(257)])
        store.conn.commit()
        assert store.conn.execute("SELECT count(*) FROM search_content_changes").fetchone()[0] == 256
        check("renewal", False)
        store.conn.execute("UPDATE nodes SET source_text='revoked' WHERE name='target'")
        store.conn.commit()
        check("revoked", True)


def test_lexical_scores_reuse_only_matching_generation_and_limit(database):
    from contextlib import closing

    with GraphStore(database) as store:
        def scores(limit, cached):
            with closing(store.load_query_graph("target", with_edges=True)) as view:
                result = view.task_scores("target", limit)
                assert view._search_prepared is not cached
                return result

        expected = scores(50, False)
        assert expected
        scores(50, True).clear()
        assert scores(50, True) == expected
        assert scores(1, False) == expected[:1]
        store.conn.execute("UPDATE nodes SET name='different', qualified_name='different' "
                           "WHERE name='target'")
        store.conn.commit()
        assert scores(50, False) != expected
