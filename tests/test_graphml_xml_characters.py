import xml.etree.ElementTree as ET

from graphician.analysis.export import export_graphml as graphml_text
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response.reports import export_graphml


def test_graphml_escapes_markup_and_replaces_forbidden_xml_characters(tmp_path):
    graph = Graph()
    source = "a&<b>\t\n🎨\x0b\ufffe.py"
    graph.add_node(Node.new(NodeKind.FUNCTION, "alpha").with_source(source, 1, 2))
    path = tmp_path / "result.graphml"
    assert export_graphml(graph, str(path))["written"]
    for xml in (path.read_bytes(), graphml_text(graph)):
        root = ET.fromstring(xml)
        fields = {item.attrib["key"]: item.text for item in root.iterfind(".//{*}data")}
        assert "a&<b>\t\n🎨��.py" in fields.values()
