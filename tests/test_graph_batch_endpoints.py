from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def test_batch_skips_missing_and_deleted_endpoints():
    graph = Graph()
    live, gone = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("f", "g")]
    graph.remove_node(gone)
    calls = Edge.extracted(EdgeKind.CALLS)
    graph.extend_edges([
        (gone.value, live.value, calls),
        (live.value, 99, calls),
        (None, live.value, calls),
        (live.value, live.value, calls),
    ])
    assert list(graph.edge_records()) == [(0, live.value, live.value, calls)]
    assert list(graph.in_neighbors(live)) == list(graph.out_neighbors(live)) == [(live, calls)]
