"""Filtered iteration retains edge identity/order across graph mutations."""
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def test_filtered_iteration_preserves_sparse_ids_and_direction():
    graph = Graph()
    a = graph.add_node(Node.new(NodeKind.FUNCTION, 'a'))
    b = graph.add_node(Node.new(NodeKind.FUNCTION, 'b'))
    first = graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    removed = graph.add_edge(b, a, Edge.extracted(EdgeKind.DEFINES))
    imported = graph.add_edge(b, a, Edge.extracted(EdgeKind.IMPORTS))
    last = graph.add_edge(b, a, Edge.extracted(EdgeKind.CALLS))
    graph.remove_edges_by_id([removed])
    assert [(eid, src, dst) for eid, src, dst, _ in graph.edges_of_kind(
        EdgeKind.CALLS, EdgeKind.IMPORTS, EdgeKind.CALLS)] == [
        (first, a, b), (imported, b, a), (last, b, a),
    ]
    graph.remove_edges_by_id([first])
    assert [eid for eid, *_ in graph.edges_of_kind(EdgeKind.CALLS)] == [last]
    assert list(graph.edges_of_kind()) == []
    assert list(graph.edges_of_kind(EdgeKind.INHERITS)) == []
