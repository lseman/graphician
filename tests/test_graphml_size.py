from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response.reports import export_graphml


def test_export_reports_bytes_for_multilingual_graph(tmp_path):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "café::読み込み").with_source("ação.py", 1, 2))
    path = tmp_path / "graph.graphml"
    result = export_graphml(graph, str(path))
    assert result["written"]
    assert "café::読み込み" in path.read_text(encoding="utf-8")
    assert result["size"] == path.stat().st_size
