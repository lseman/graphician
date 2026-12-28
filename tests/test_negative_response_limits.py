import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _dispatch


@pytest.mark.parametrize(("operation", "key"), [
    ("core", "hits"), ("hub_nodes", "hits"), ("god_nodes", "hits"),
    ("callees_of", "callees"), ("flows", "hits"),
])
def test_negative_limits_do_not_expose_all_but_last(operation, key):
    graph = Graph()
    a, b, c = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in "abc"]
    for dst in (b, c):
        graph.add_edge(a, dst, Edge.extracted(EdgeKind.CALLS))
        flow = graph.add_node(Node.new(NodeKind.FLOW, f"flow{dst.value}"))
        graph.add_edge(dst, flow, Edge.extracted(EdgeKind.ENTRY_OF))
    params = {"target": "a", "limit": -1, "min_degree": 1}
    assert _dispatch(operation, graph, params, "full", "")[key] == []
    params["limit"] = 1
    assert len(_dispatch(operation, graph, params, "full", "")[key]) == 1
