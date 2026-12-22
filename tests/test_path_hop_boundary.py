"""Paths at the hop boundary must not expand their outgoing adjacency."""

from itertools import pairwise

import pytest

from graphician.analysis import native as native_module
from graphician.analysis.paths import PathQuery, find_top_paths
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


@pytest.mark.parametrize("native", [True])
@pytest.mark.parametrize("max_hops", [0, 1, 2])
def test_paths_ending_at_hop_limit_remain_eligible(monkeypatch, native, max_hops):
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
