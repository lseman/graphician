from graphician.analysis.diff import graph_diff
from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind


def test_diff_matches_parallel_edges_by_occurrence_across_snapshots():
    base, head = Graph(), Graph()
    for graph in (base, head):
        a, b = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("a", "b")]
        graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    extra = [head.add_edge(a, b, Edge.extracted(EdgeKind.CALLS)) for _ in range(2)]
    forward = graph_diff(base, head)
    reverse = graph_diff(head, base)
    assert [row["id"] for row in forward["added_edges"]] == [eid.value for eid in extra]
    assert forward["added_edges"] == reverse["removed_edges"]
    assert forward["removed_edges"] == reverse["added_edges"] == []
