from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _dispatch


def test_traverse_hop_alias_obeys_depth_validation_and_precedence():
    graph = Graph()
    a, b = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in "ab"]
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))

    def traverse(**params):
        return _dispatch("traverse", graph, {"target": "a", **params}, "full", "")

    assert len(traverse(max_hops=0)["nodes"]) == 1
    assert len(traverse(max_hops=0, max_depth=1)["nodes"]) == 2
    assert "error" in traverse(max_hops=9)
