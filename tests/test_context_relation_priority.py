from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.context import _nearby_definitions


def test_direct_call_precedes_same_named_definition() -> None:
    graph = Graph()
    anchor = graph.add_node(Node.new(NodeKind.FUNCTION, "file::main.py::run"))
    local = graph.add_node(Node.new(NodeKind.FUNCTION, "file::main.py::load"))
    remote = graph.add_node(Node.new(NodeKind.FUNCTION, "file::lib.py::load"))
    graph.add_edge(anchor, local, Edge.extracted(EdgeKind.DEFINES))
    assert _nearby_definitions(graph, "load", anchor) == ([local], "defines")
    graph.add_edge(anchor, remote, Edge.extracted(EdgeKind.CALLS))
    assert _nearby_definitions(graph, "load", anchor) == ([remote], "calls")
