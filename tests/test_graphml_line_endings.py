import xml.etree.ElementTree as ET

from graphician.analysis.export import export_graphml as graphml_text
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response.reports import export_graphml


def test_graphml_preserves_source_line_endings_and_literal_references(tmp_path):
    graph = Graph()
    source = "a\rb\r\nc\nd&#13;.py"
    graph.add_node(Node.new(NodeKind.FUNCTION, "alpha").with_source(source, 1, 2))
    path = tmp_path / "result.graphml"
    export_graphml(graph, str(path))
    for xml, key in ((path.read_bytes(), "source"), (graphml_text(graph), "file")):
        root = ET.fromstring(xml)
        assert root.findtext(f".//{{*}}data[@key='{key}']") == source
