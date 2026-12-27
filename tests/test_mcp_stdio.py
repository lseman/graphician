"""Exercise the same stdio envelope an MCP client sends."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from graphician.core import Graph, Node, NodeKind
from graphician.persistence.store import GraphStore


def test_standard_stdio_uses_selected_database_and_silences_notifications(tmp_path):
    database = tmp_path / 'selected.db'
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::unique_stdio_marker')
                   .with_source('app.py', 1, 1)
                   .with_source_text('def unique_stdio_marker(): pass'))
    with GraphStore(database) as store:
        store.save_graph(graph)
    messages = [
        {'id': 1, 'method': 'initialize'},
        {'method': 'notifications/initialized'},
        {'id': 2, 'method': 'tools/list'},
        {'id': 3, 'method': 'tools/call', 'params': {
            'name': 'search_graph', 'arguments': {'query': 'unique_stdio_marker'}}},
        {'id': 4, 'method': 'tools/call', 'params': {
            'name': 'graphician', 'arguments': {'operation': 'search', 'params': {'query': 'unique_stdio_marker'}}}},
        {'id': 5, 'method': 'tools/call', 'params': {'name': 'search_graph', 'arguments': []}},
    ]
    payload = '\n'.join(json.dumps(dict(jsonrpc='2.0', **m)) for m in messages)
    result = subprocess.run(
        [sys.executable, '-m', 'graphician', '--db', str(database), 'mcp-server'],
        input=payload + '\n{bad json\n[]\n', text=True, capture_output=True,
        cwd=tmp_path, env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / 'src')),
        timeout=20, check=True,
    )
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    assert [reply.get('id') for reply in replies] == [1, 2, 3, 4, 5, None, None]
    data = json.loads(replies[2]['result']['content'][0]['text'])
    assert data['hits'][0]['name'] == 'unique_stdio_marker'
    assert [r['error']['code'] for r in replies[3:]] == [-32602, -32602, -32700, -32600]
    assert not (tmp_path / 'graphician.db').exists()


def test_response_operations_do_not_load_transport_graph(tmp_path, monkeypatch):
    from graphician.interfaces.transport.mcp import GraphicianMCP
    server = GraphicianMCP(str(tmp_path / 'empty.db'))
    def unexpected():
        raise AssertionError('duplicate graph load')
    monkeypatch.setattr(server, '_execute_operation', unexpected, raising=False)
    response = server._handle_tool_call({'name': 'search_graph', 'arguments': {'query': 'missing'}}, 1)
    assert 'error' not in response
    assert not hasattr(server, 'graph')


def test_advertised_aliases_route_and_unimplemented_tools_are_hidden(tmp_path, monkeypatch):
    from graphician.interfaces.transport import mcp, mcp_tools
    server = mcp.GraphicianMCP(str(tmp_path / 'empty.db'))
    calls = []
    def respond(db, operation, params):
        calls.append(operation)
        return {'operation': operation}
    monkeypatch.setattr(mcp, 'tool_response_cached', respond)
    advertised = {tool['name'] for tool in server._handle_tools_list(1)['result']['tools']}
    assert advertised == set(mcp_tools.TOOL_MAP) == set(mcp_tools.get_tool_names())
    assert len(advertised) == len(mcp_tools.TOOL_DEFS)
    assert advertised.isdisjoint({
        "query_graph", "get_code_snippet", "get_file_outline", "get_graph_schema",
        "get_architecture", "trace_path",
    })
    for name, operation in mcp_tools.OPERATION_ALIASES.items():
        assert name in advertised
        schema = mcp_tools.TOOL_MAP[name]['inputSchema']
        args = {key: 'symbol' for key in schema.get('required', [])}
        response = server._handle_tool_call({'name': name, 'arguments': args}, 2)
        assert response['result']['isError'] is False
        assert calls[-1] == operation


def test_all_mcp_operations_share_cache_and_refresh_after_database_replacement(tmp_path, monkeypatch):
    from graphician.interfaces.transport.mcp import GraphicianMCP
    database = tmp_path / 'selected.db'
    first, second = Graph(), Graph()
    first.add_node(Node.new(NodeKind.FUNCTION, 'first'))
    second.add_node(Node.new(NodeKind.FUNCTION, 'second'))
    with GraphStore(database) as store:
        store.save_graph(first)
    original = GraphStore.load_graph
    loads = []
    def load(store):
        loads.append(store.db_path)
        return original(store)
    monkeypatch.setattr(GraphStore, 'load_graph', load)
    server = GraphicianMCP(str(database))
    params = {'target': 'first', 'no_hints': True}
    assert server._dispatch_tool('status', params)['nodes'] == 1
    assert server._dispatch_tool('callers_of', params)['callers'] == []
    assert len(loads) == 1
    with GraphStore(database) as store:
        store.save_graph(second)
    assert server._dispatch_tool('callers_of', params)['error'] == 'target not found: first'
    assert server._dispatch_tool('status', params)['nodes'] == 1
    assert len(loads) == 2


def test_only_named_mcp_tools_are_accepted(tmp_path):
    from graphician.interfaces.transport.mcp import GraphicianMCP
    server = GraphicianMCP(str(tmp_path / 'unused.db'))
    for params in [
        {'name': 'graphician', 'arguments': {'operation': 'status'}},
        {'operation': 'status'}, {'tool_name': 'status'},
        {'name': 'token-savings', 'arguments': {}},
    ]:
        result = server._handle_tool_call(params, 1)
        assert result['error']['code'] == -32602
    assert not (tmp_path / 'unused.db').exists()


def test_advertised_prompts_render_through_protocol_without_loading_graph(tmp_path, monkeypatch):
    from graphician.interfaces.transport.mcp import GraphicianMCP
    def unavailable(*args, **kwargs):
        raise AssertionError('prompt templates must not load the graph')
    monkeypatch.setattr(GraphStore, 'load_graph', unavailable)
    server = GraphicianMCP(str(tmp_path / 'unused.db'))
    listing = server._handle_request({'id': 1, 'method': 'prompts/list'})
    names = {prompt['name'] for prompt in listing['result']['prompts']}
    assert names == {'review_changes', 'architecture_map', 'debug_issue',
                     'onboard_developer', 'pre_merge_check'}
    for name in names:
        result = server._handle_request({'id': 2, 'method': 'prompts/get', 'params': {
            'name': name, 'arguments': {'base': 'cleanup/base', 'description': 'broken request'}}})
        messages = result['result']['messages']
        assert messages[0]['role'] == 'user'
        text = messages[0]['content']['text']
        assert 'minimal_context' in text
        if name in {'review_changes', 'pre_merge_check'}:
            assert 'cleanup/base' in text
        if name == 'debug_issue':
            assert 'broken request' in text
    unknown = server._handle_request({'id': 3, 'method': 'prompts/get', 'params': {'name': 'missing'}})
    assert unknown['error']['code'] == -32602
    assert not (tmp_path / 'unused.db').exists()


def test_ping_and_invalid_prompt_arguments_preserve_request_id():
    from graphician.interfaces.transport.mcp import GraphicianMCP
    server = GraphicianMCP()
    request = {"jsonrpc": "2.0", "method": "ping"}
    assert server._handle_request(request) is None
    assert server._handle_request(dict(request, id=0)) == {"jsonrpc": "2.0", "id": 0, "result": {}}
    for params in ({"name": []}, {"name": "debug_issue", "arguments": []},
                   {"name": "debug_issue", "arguments": {"description": 42}}):
        reply = server._handle_request(dict(request, id=7, method="prompts/get", params=params))
        assert reply["id"] == 7
        assert reply["error"]["code"] == -32602


def test_mcp_rejects_invalid_arguments_before_dispatch(tmp_path):
    from graphician.interfaces.transport.mcp import GraphicianMCP

    server = GraphicianMCP(str(tmp_path / "missing.db"))
    for tool, args in [
        ("impact_analysis", {}),
        ("minimal_context", {"target": "x", "mode": "unknown"}),
        ("minimal_context", {"target": "x", "edge_kinds": [42]}),
        ("search_graph", {"query": "x", "limit": 0}),
    ]:
        reply = server._handle_request({
            "id": 7, "method": "tools/call", "params": {"name": tool, "arguments": args},
        })
        assert reply["id"] == 7
        assert reply["error"]["code"] == -32602
