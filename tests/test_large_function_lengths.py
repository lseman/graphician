from graphician.analysis.analysis_tools import find_large_functions
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response.analysis import large_functions_json


def test_large_functions_accept_either_line_count_representation():
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "span").with_source("app.py", 10, 110))
    graph.add_node(Node.new(NodeKind.METHOD, "count").with_property("line_count", 90))
    graph.add_node(Node.new(NodeKind.FUNCTION, "unknown").with_property("line_count", "bad"))
    direct = find_large_functions(graph, min_lines=90)
    structured = large_functions_json(graph, min_lines=90)
    assert [row["line_count"] for row in direct["large_functions"]] == [100, 90]
    assert [row["lines"] for row in structured["hits"]] == [100, 90]
