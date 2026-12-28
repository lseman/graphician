from graphician.analysis.search.fusion import fts_ranked_search
from graphician.analysis.search.search import ranked_search
from graphician.core import Graph, Node, NodeKind


def test_search_without_cached_qualified_names():
    graph = Graph(search_names=False)
    node = Node.new(NodeKind.FUNCTION, "module::Example")
    expected = graph.add_node(node)
    assert [hit.id for hit in ranked_search(graph, "Example")] == [expected]
    hits = fts_ranked_search(graph, "module.Example", fts_hits=[(node.qualified_name, 1.0)])
    assert [hit.id for hit in hits] == [expected]
    assert "qualified_boost" in hits[0].reasons
