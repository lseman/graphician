from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.flows import handle_test_coverage
from graphician.interfaces.cli.response.impact import handle_impact
from graphician.interfaces.cli.response.paths import handle_paths
from graphician.interfaces.cli.response.reviews import counterfactual_json, traverse_json


def test_numeric_targets_follow_the_same_edges_as_qualified_names():
    graph = Graph()
    a, b = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("mod::a", "mod::b")]
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    target = str(a.value)
    assert counterfactual_json(graph, target)["unreachable_count"] == 1
    assert traverse_json(graph, target)["nodes"] == traverse_json(graph, "mod::a")["nodes"]
    assert handle_impact(graph, {"target": target})["total"] == 1
    coverage = handle_test_coverage(graph, "", {"target": target})
    assert coverage["result"]["missing"][0]["qualified_name"] == "mod::a"
    assert "error" in traverse_json(graph, "999")
    assert "error" in handle_paths(graph, {"from": target, "to": "999"})
