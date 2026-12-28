import xml.etree.ElementTree as ET

from graphician.interfaces.transport.mcp import GraphicianMCP


def test_graphml_requires_destination_and_reports_write_failure(tmp_path):
    db = tmp_path / "graph.db"
    server = GraphicianMCP(str(db))

    def export(**arguments):
        return server._handle_tool_call({"name": "export_graphml", "arguments": arguments}, 1)

    assert export()["error"]["code"] == -32602
    assert export(output="")["error"]["code"] == -32602
    assert not db.exists()
    path = tmp_path / "output.graphml"
    assert not export(output=str(path))["result"]["isError"]
    assert ET.parse(path).getroot().tag.endswith("}graphml")
    assert export(output=str(tmp_path))["result"]["isError"]
