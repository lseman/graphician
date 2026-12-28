from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.impact import handle_impact


def test_impact_limit_keeps_total_and_closest_neighbors():
    graph = Graph()
    a, b, c = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in "abc"]
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(b, c, Edge.extracted(EdgeKind.CALLS))
    for limit in (1, 0, 2):
        result = handle_impact(graph, {"target": "a", "limit": limit})
        assert result["total"] == 2
        assert [hit["qualified_name"] for hit in result["impacted"]] == ["b", "c"][:limit]
