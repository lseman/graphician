import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def interrupted(record):
    yield record
    raise ValueError("bad record")


def test_partial_node_batch_invalidates_snapshot():
    graph = Graph()
    revision = graph._native_revision
    with pytest.raises(ValueError, match="bad record"):
        graph.extend_nodes(interrupted(Node.new(NodeKind.FUNCTION, "f")))
    assert graph.find_by_qname("f") is not None
    assert graph._native_revision > revision


def test_partial_edge_batch_keeps_unique_ids_and_invalidates_snapshot():
    graph = Graph()
    node = graph.add_node(Node.new(NodeKind.FUNCTION, "f"))
    revision = graph._native_revision
    calls = Edge.extracted(EdgeKind.CALLS)
    with pytest.raises(ValueError, match="bad record"):
        graph.extend_edges(interrupted((node.value, node.value, calls)))
    assert graph._native_revision > revision
    graph.add_edge(node, node, Edge.extracted(EdgeKind.DEFINES))
    assert graph.edge_count() == 2
    assert [edge.kind for _, edge in graph.out_neighbors(node)] == [EdgeKind.CALLS, EdgeKind.DEFINES]
