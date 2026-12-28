import pytest

from graphician.interfaces.transport import mcp


@pytest.mark.parametrize(("name", "arguments", "expected"), [
    ("paths_between", {"source": "a", "target": "b"}, {"from": "a", "to": "b"}),
    ("rename_preview", {"qname": "a", "new_name": "b"}, {"target": "a", "new_name": "b"}),
    ("find_related", {"qname": "a"}, {"target": "a"}),
    ("callers_of", {"target": "f", "max_callers": 2}, {"target": "f", "limit": 2}),
    ("callees_of", {"target": "f", "max_callees": 1}, {"target": "f", "limit": 1}),
    ("flows", {"top": 3}, {"limit": 3}),
])
def test_mcp_schema_arguments_reach_shared_operations(monkeypatch, name, arguments, expected):
    received = []
    original = arguments.copy()

    def respond(db, operation, params):
        received.append(params)
        return {}

    monkeypatch.setattr(mcp, "tool_response_cached", respond)
    request = {"name": name, "arguments": arguments}
    reply = mcp.GraphicianMCP()._handle_tool_call(request, 1)
    assert not reply["result"]["isError"]
    assert received == [expected]
    assert arguments == original
