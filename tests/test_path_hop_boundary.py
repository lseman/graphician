"""Paths at the hop boundary must not expand their outgoing adjacency."""

from itertools import pairwise

import pytest

from graphician._extract import HAS_RUST
from graphician.analysis import native as native_module
from graphician.analysis.paths import PathQuery, find_top_paths
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


@pytest.mark.parametrize("max_hops", [0, 1, 2])
def test_path_search_does_not_expand_at_hop_boundary(monkeypatch, max_hops):
    monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    graph = Graph()
    nodes = [graph.add_node(Node.new(NodeKind.FUNCTION, f"node_{i}")) for i in range(5)]
    for source, target in pairwise(nodes):
        graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    expanded = []
    original = graph.out_neighbors

    def neighbors(node_id):
        expanded.append(node_id)
        return original(node_id)

    monkeypatch.setattr(graph, "out_neighbors", neighbors)
    assert find_top_paths(graph, PathQuery(nodes[0], nodes[-1], max_hops=max_hops)) == []
    assert expanded == nodes[:max_hops]


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("max_hops", [0, 1, 2])
def test_paths_ending_at_hop_limit_remain_eligible(monkeypatch, native, max_hops):
    if native and not HAS_RUST:
        pytest.skip("native graph unavailable")
    if not native:
        monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    graph = Graph()
    nodes = [graph.add_node(Node.new(NodeKind.FUNCTION, f"node_{i}")) for i in range(4)]
    for source, target in pairwise(nodes):
        graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    paths = find_top_paths(graph, PathQuery(nodes[0], nodes[max_hops], max_hops=max_hops))
    if max_hops == 0:
        assert paths == []  # This API returns nonempty edge paths only.
    else:
        assert len(paths) == 1
        assert paths[0].nodes == nodes[:max_hops + 1]
        assert paths[0].cost == pytest.approx(max_hops)
