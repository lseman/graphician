from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind


def test_rename_collision_removes_all_incident_records():
    graph = Graph()
    old, keep, peer = [
        graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("old", "keep", "peer")
    ]
    for src, dst in (
        (old, old), (old, keep), (keep, old), (keep, keep),
        (peer, old), (peer, keep), (old, peer),
    ):
        graph.add_edge(src, dst, Edge.extracted(EdgeKind.CALLS))

    assert graph.rename_node(old, "keep", "keep") == keep
    assert graph.edge_count() == 3
    assert {(src, dst) for _, src, dst, _ in graph.edges()} == {
        (keep, keep), (keep, peer), (peer, keep),
    }
    assert {node for node, _ in graph.in_neighbors(keep)} == {keep, peer}
    assert {node for node, _ in graph.out_neighbors(keep)} == {keep, peer}
