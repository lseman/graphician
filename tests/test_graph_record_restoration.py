"""Bulk restoration retains scalar graph semantics and cache invalidation."""
from copy import deepcopy

import pytest

from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind
from graphician.persistence.utils import graph_from_payload, graph_to_payload


def scalar(payload, search_names):
    graph = Graph(search_names=search_names)
    for item in payload['nodes']:
        graph.add_node(Node(kind=NodeKind(item['kind']), name=item['name'],
                           qualified_name=item['qualified_name'], source_uri=item.get('source_uri'),
                           properties=item.get('properties', {}), source_text=item.get('source_text')))
    for item in payload['edges']:
        source, target = graph.find_by_qname(item['source']), graph.find_by_qname(item['target'])
        if source is not None and target is not None:
            graph.add_edge(source, target, Edge(EdgeKind(item['kind']), Confidence(item['confidence']),
                                               item.get('properties', {})))
    return graph


@pytest.mark.parametrize('search_names', [False, True])
def test_record_restoration_matches_scalar_order_aliases_parallel_edges_and_loops(search_names):
    payload = {'nodes': [
        {'kind': 'function', 'name': 'parseHTTP', 'qualified_name': 'app::parseHTTP', 'source_uri': 'app.py', 'source_text': 'first'},
        {'kind': 'function', 'name': 'helper', 'qualified_name': 'app::helper'},
        {'kind': 'function', 'name': 'parseHTTP', 'qualified_name': 'app::parseHTTP', 'properties': {'extra': 1}, 'source_text': 'later'},
    ], 'edges': [
        {'source': 'app::parseHTTP', 'target': 'app::helper', 'kind': 'calls', 'confidence': 'extracted'},
        {'source': 'app::parseHTTP', 'target': 'app::helper', 'kind': 'calls', 'confidence': 'inferred', 'properties': {'score': .7}},
        {'source': 'app::helper', 'target': 'app::helper', 'kind': 'calls', 'confidence': 'extracted'},
        {'source': 'missing', 'target': 'app::helper', 'kind': 'invalid-kind', 'confidence': 'invalid-confidence'},
    ]}
    expected = scalar(deepcopy(payload), search_names)
    actual = graph_from_payload(deepcopy(payload), search_names=search_names)
    assert graph_to_payload(actual) == graph_to_payload(expected)
    assert list(actual._by_qname.items()) == list(expected._by_qname.items())
    assert actual.edge_count() == 3
    restored = actual.node(actual.find_by_qname('app::parseHTTP'))
    assert restored.source_text == 'first' and restored.properties['extra'] == 1
    assert [node.normalized_name for _, node in actual.nodes()] == [node.normalized_name for _, node in expected.nodes()]
    # Fresh snapshots must continue to behave as mutable graphs, including
    # score-driven native/community cache invalidation after loading.
    edge = next(edge for _, _, _, edge in actual.edges() if edge.confidence == Confidence.INFERRED)
    edge._watch_native_snapshot(actual, 1)
    actual._community_results[(actual._native_revision, ())] = {}
    edge.properties['score'] = .2
    assert not actual._community_results
    actual.remove_node(actual.find_by_qname('app::helper'))
    assert actual.edge_count() == 0
    new = actual.add_node(Node.new(NodeKind.FUNCTION, 'new'))
    assert new.value == 2


def test_loaded_edges_own_their_evidence_and_track_scores(tmp_path):
    from graphician.persistence.store import GraphStore

    graph = Graph()
    first = graph.add_node(Node.new(NodeKind.FUNCTION, 'app::first'))
    second = graph.add_node(Node.new(NodeKind.FUNCTION, 'app::second'))
    for _ in range(2):
        graph.add_edge(first, second, Edge(EdgeKind.CALLS, Confidence.INFERRED,
                                           {'score': .7, 'sites': [{'line': 1}]}))
    with GraphStore(tmp_path / 'graph.db') as store:
        store.save_graph(graph)
        loaded = store.load_graph()
    assert graph_to_payload(loaded) == graph_to_payload(graph)
    one, other = (edge for _, _, _, edge in loaded.edge_records())
    one.properties['sites'][0]['line'] = 9
    assert other.properties['sites'] == [{'line': 1}]
    one._watch_native_snapshot(loaded, 0)
    revision = loaded._native_revision
    one.properties['score'] = .2
    assert loaded._native_revision == revision + 1
    assert other.score() == .7


@pytest.mark.parametrize(('name', 'expected'), [
    ('HTTPRequestParser', 'http request parser'), ('extract_dir', 'extract dir'),
    ('utf8Decode', 'utf 8 decode'), ('src/app.py::load', 'src app py load'),
    ('naïveCafé', 'na ve caf'), ('a\x1fb\x7f', 'a b'), ('', ''),
])
def test_identifier_normalization(name, expected):
    from graphician.core.normalize import _normalize_identifier

    assert _normalize_identifier(name) == expected


def test_bulk_and_point_reads_match_with_sparse_ids_and_shared_metadata(tmp_path):
    from graphician.persistence.store import GraphStore

    graph = Graph()
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, f"file::a.py::{name}")
                          .with_source("a.py", i, i).with_source_text(f"def {name}(): pass"))
           for i, name in enumerate(("first", "removed", "last"), 1)]
    for _ in range(2):
        graph.add_edge(ids[0], ids[2], Edge.inferred(EdgeKind.CALLS, 0.75))
    with GraphStore(tmp_path / "sparse.db") as store:
        store.save_graph(graph)
        store.conn.execute("DELETE FROM nodes WHERE name='removed'")
        for table in ("nodes", "edges"):
            store.conn.execute(f"UPDATE {table} SET valid_from='revision-a', valid_to='revision-b'")
        expected = [store._row_to_node(row) for row in store.conn.execute("SELECT * FROM nodes ORDER BY id")]
        full = store.load_graph()
        search = store.load_search_graph()
    nodes = list(full.nodes())
    assert nodes == list(search.nodes())
    assert search.edge_count() == 0
    for (_, node), reference in zip(nodes, expected, strict=True):
        reference.normalized_name = node.normalized_name
        reference.normalized_qname = node.normalized_qname
        assert node == reference
    assert nodes[0][1].source_uri is nodes[1][1].source_uri
    assert [row[1:3] for row in full.edge_records()] == [(0, 1), (0, 1)]
    a, b = (row[-1] for row in full.edge_records())
    assert a.valid_from == "revision-a" and a.valid_from is b.valid_from
    assert a.valid_to == "revision-b" and a.valid_to is b.valid_to
    a.properties["score"] = 0.25
    assert b.score() == 0.75
