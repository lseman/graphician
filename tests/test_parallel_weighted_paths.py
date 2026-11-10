"""Weighted path evidence identifies the selected parallel edges."""

import pytest

from graphician._extract import HAS_RUST
from graphician.analysis import native as native_module
from graphician.analysis.paths import PathQuery, find_top_paths
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("filter_kind", [False, True])
def test_weighted_path_reports_the_edge_used_for_its_cost(monkeypatch, native, filter_kind):
    if native and not HAS_RUST:
        pytest.skip("native graph unavailable")
    if not native:
        monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    graph = Graph()
    source = graph.add_node(Node.new(NodeKind.FUNCTION, "source"))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    # The first edge must not supply metadata for the selected second edge.
    graph.add_edge(source, target, Edge.inferred(EdgeKind.IMPORTS, 0.1))
    graph.add_edge(source, target, Edge.inferred(EdgeKind.CALLS, 0.8))
    query = PathQuery(source, target, min_confidence=0.5,
                      edge_kinds=[EdgeKind.CALLS] if filter_kind else None)
    path = find_top_paths(graph, query, limit=1)[0]
    assert path.nodes == [source, target]
    assert path.cost == pytest.approx(1.25)
    assert path.edges[0][0] is EdgeKind.CALLS
    assert path.edges[0][1] == pytest.approx(0.8)


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("sparse_ids", [False, True])
def test_path_diversity_is_independent_of_node_id_layout(monkeypatch, native, sparse_ids):
    if native and not HAS_RUST:
        pytest.skip("native graph unavailable")
    if not native:
        monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    graph = Graph()
    if sparse_ids:
        removed = [graph.add_node(Node.new(NodeKind.FUNCTION, f"removed_{i}"))
                   for i in range(10)]
        for node_id in removed:
            graph.remove_node(node_id)
    source = graph.add_node(Node.new(NodeKind.FUNCTION, "source"))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    for score in (1.0, 0.9, 0.8, 0.7, 0.6):
        graph.add_edge(source, target, Edge.inferred(EdgeKind.CALLS, score))
    paths = find_top_paths(graph, PathQuery(source, target), limit=5)
    # The existing diversity policy accepts the first three overlapping paths.
    # Internal dense indices must not change that policy for persisted IDs.
    assert len(paths) == 3
    assert [path.cost for path in paths] == pytest.approx([1.0, 1 / 0.9, 1 / 0.8])
    assert [path.edges[0][1] for path in paths] == pytest.approx([1.0, 0.9, 0.8])
