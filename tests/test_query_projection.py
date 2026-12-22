"""Projection candidates must preserve complete hybrid responses and snapshots."""
import pytest

from graphician.analysis.search import hybrid_search
from graphician.core import Graph, Node, NodeKind
from graphician.persistence.embeddings.local import DEFAULT_EMBEDDING_MODEL, semantic_embedding
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize('embeddings', [False, True])
def test_projection_matches_all_channels_and_hydrates_only_candidates(tmp_path, embeddings):
    path = tmp_path / 'index.db'
    graph = Graph()
    for i in range(120):
        name = ['parseHTTP', 'parse_http', 'CaféWorker', 'keys', 'helper'][i % 5] + str(i)
        graph.add_node(Node.new(NodeKind.FUNCTION, f'file::pkg/{i}.py::{name}')
                       .with_source(f'pkg/{i}.py', i + 1, i + 3)
                       .with_source_text(f'def {name}():\n    """Renew encryption secrets."""\n    return {i}'))
    with GraphStore(path) as store:
        store.save_graph(graph)
        if embeddings:
            store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
                node.qualified_name: semantic_embedding(node.source_text)
                for _, node in graph.nodes()})
        full = store.load_search_graph()
        for query in ['parseHTTP0', 'parse_http', 'CaféWorker', 'renew encryption secrets',
                      'pkg/13', 'rtky', '2', '', 'zz_missing', 'nodeid', 'HTTP café']:
            for limit in [0, 1, 10]:
                projection = store.load_query_graph(query)
                assert hybrid_search(projection, query, limit=limit, store=store) == hybrid_search(
                    full, query, limit=limit, store=store)
                projection.close()
        projection = store.load_query_graph('helper119')
        hybrid_search(projection, 'helper119', limit=1, store=store)
        assert projection._full is None
        assert len(projection._nodes) < 120
        projection.close()


def test_projection_invalidates_after_direct_writes_and_keeps_old_snapshot(tmp_path):
    path = tmp_path / 'index.db'
    with GraphStore(path) as store:
        graph = Graph()
        graph.add_node(Node.new(NodeKind.FUNCTION, 'file::a.py::old').with_source('a.py', 1, 1))
        graph.add_node(Node.new(NodeKind.FUNCTION, 'file::a.py::target').with_source('a.py', 2, 2))
        store.save_graph(graph)
        old = store.load_query_graph('target')
        store.conn.execute("DELETE FROM nodes WHERE name='old'")
        store.conn.execute("UPDATE nodes SET source_text='new body' WHERE name='target'")
        store.conn.commit()
        nid = old.find_by_qname('file::a.py::target')
        assert nid.value == 1
        assert old.node(nid).source_text is None
        fresh = store.load_query_graph('target')
        nid = fresh.find_by_qname('file::a.py::target')
        assert nid.value == 0
        assert fresh.node(nid).source_text == 'new body'
        old.close()
        fresh.close()


def test_long_query_keeps_general_fallback_instead_of_exceeding_sql_limits(tmp_path):
    with GraphStore(tmp_path / 'index.db') as store:
        store.save_graph(Graph())
        query = ' '.join(f'term{i}' for i in range(200))
        assert hybrid_search(store.load_query_graph(query), query, store=store) == hybrid_search(
            store.load_search_graph(), query, store=store)


def test_a_query_view_can_be_reused_for_a_different_query(tmp_path):
    with GraphStore(tmp_path / 'index.db') as store:
        graph = Graph()
        for name in ('first', 'second'):
            graph.add_node(Node.new(NodeKind.FUNCTION, f'file::a.py::{name}').with_source('a.py', 1, 2))
        store.save_graph(graph)
        view = store.load_query_graph('first')
        hybrid_search(view, 'first', store=store)
        assert hybrid_search(view, 'second', store=store) == hybrid_search(store.load_search_graph(), 'second', store=store)
        view.close()


def test_query_inside_an_uncommitted_write_sees_its_own_changes(tmp_path):
    with GraphStore(tmp_path / 'index.db') as store:
        graph = Graph()
        graph.add_node(Node.new(NodeKind.FUNCTION, 'file::a.py::first').with_source('a.py', 1, 2))
        store.save_graph(graph)
        store.prepare_search()
        store.conn.execute("UPDATE nodes SET name='renamed',qualified_name='file::a.py::renamed'")
        assert hybrid_search(store.load_query_graph('renamed'), 'renamed', store=store) == hybrid_search(
            store.load_search_graph(), 'renamed', store=store)
        store.conn.rollback()
