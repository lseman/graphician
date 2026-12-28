from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def test_rename_collision_preserves_distinct_evidence_in_both_directions():
    graph = Graph()
    old, keep, peer = [
        graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("old", "keep", "peer")
    ]
    for endpoint, score in ((keep, 0.5), (old, 0.3), (old, 0.5)):
        graph.add_edge(peer, endpoint, Edge.inferred(EdgeKind.CALLS, score))
        graph.add_edge(endpoint, peer, Edge.inferred(EdgeKind.CALLS, score))

    graph.rename_node(old, "keep", "keep")
    for neighbors in (graph.in_neighbors, graph.out_neighbors):
        assert sorted(edge.score() for _, edge in neighbors(keep)) == [0.3, 0.5]
