"""Paths at the hop boundary must not expand their outgoing adjacency."""

from itertools import pairwise

import pytest

from graphician.analysis.paths import PathQuery, find_paths, find_top_paths
from graphician.core import Edge, EdgeKind, Graph, Node, NodeId, NodeKind


@pytest.mark.parametrize("max_hops", [0, 1, 2])
def test_paths_ending_at_hop_limit_remain_eligible(max_hops):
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


@pytest.mark.parametrize("kinds, accepted", [
    (None, True),
    ((), False),
    ((EdgeKind.CALLS,), True),
    ((EdgeKind.IMPORTS,), False),
])
def test_path_searches_share_kind_filters(kinds, accepted):
    graph = Graph()
    source = graph.add_node(Node.new(NodeKind.FUNCTION, "source"))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    query = PathQuery(source, target, edge_kinds=kinds)
    expected = [[source, target]] if accepted else []
    assert find_paths(graph, query) == expected
    assert [path.nodes for path in find_top_paths(graph, query)] == expected
    assert find_top_paths(graph, query, expansion_budget=0) == []


@pytest.mark.parametrize("confidence", [-0.1, 1.1, float("nan"), float("inf")])
def test_path_query_rejects_invalid_confidence(confidence):
    with pytest.raises(ValueError, match="min_confidence"):
        PathQuery(NodeId(1), min_confidence=confidence)


def test_path_query_rejects_negative_hops():
    with pytest.raises(ValueError, match="max_hops"):
        PathQuery(NodeId(1), max_hops=-1)
