from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.search import find_related_json


def test_related_lookup_accepts_existing_ids_and_prefers_exact_names():
    graph = Graph()
    a, b = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("mod::a", "mod::b")]
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    numeric = str(a.value)
    assert find_related_json(graph, numeric)["related"] == find_related_json(graph, "mod::a")["related"]
    graph.add_node(Node.new(NodeKind.FUNCTION, numeric))
    assert find_related_json(graph, numeric)["related"] == []
