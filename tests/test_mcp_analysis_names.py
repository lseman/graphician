import json

import pytest

from graphician.interfaces.transport.mcp import GraphicianMCP


@pytest.mark.parametrize("name", ["articulation_points", "surprise_scoring"])
def test_named_analysis_tools_have_routable_handlers(tmp_path, name):
    server = GraphicianMCP(str(tmp_path / "graph.db"))
    reply = server._handle_tool_call({"name": name, "arguments": {}}, 1)
    result = reply["result"]
    payload = json.loads(result["content"][0]["text"])
    assert not result["isError"], payload
    assert payload["hits"] == []
