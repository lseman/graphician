from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import _dispatch


def test_large_function_threshold_is_independent_of_hit_limit():
    graph = Graph()
    for end in (10, 40, 60, 110):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"f{end}").with_source("a.py", 1, end))
    for limit in (1, 10):
        params = {"min_lines": 30, "limit": limit}
        result = _dispatch("large_functions", graph, params, "full", "")
        assert result["total"] == 3
        assert len(result["hits"]) == min(3, limit)
    result = _dispatch("large_functions", graph, {"limit": 1}, "full", "")
    assert result["total"] == 1
