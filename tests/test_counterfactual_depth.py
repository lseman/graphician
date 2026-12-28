from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _dispatch


def test_counterfactual_depth_overrides_legacy_limit():
    graph = Graph()
    a, b, c = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in "abc"]
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(b, c, Edge.extracted(EdgeKind.CALLS))

    def lost(**params):
        result = _dispatch("counterfactual", graph, {"target": "a", **params}, "full", "")
        return result["unreachable_count"]

    assert lost(max_depth=0) == 0
    assert lost(max_depth=1) == lost(limit=1) == 1
    assert lost(max_depth=2, limit=1) == 2
