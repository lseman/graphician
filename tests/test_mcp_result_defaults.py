import json

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.transport.mcp import GraphicianMCP
from graphician.persistence.store import GraphStore


def test_mcp_result_defaults_and_explicit_overrides(tmp_path):
    graph = Graph()
    root = graph.add_node(Node.new(NodeKind.FUNCTION, "entry"))
    for i in range(30):
        node = graph.add_node(Node.new(NodeKind.FUNCTION, f"alpha{i}").with_source("app.py", i, i))
        graph.add_edge(root, node, Edge.extracted(EdgeKind.CALLS))
    db = tmp_path / "g.db"
    with GraphStore(db) as store:
        store.save_graph(graph)
    server = GraphicianMCP(str(db))

    def call(name, **args):
        original = args.copy()
        reply = server._handle_tool_call({"name": name, "arguments": args}, 1)
        assert args == original
        return json.loads(reply["result"]["content"][0]["text"])

    assert len(call("search_graph", query="alpha")["hits"]) == 20
    assert len(call("search_graph", query="alpha", limit=28)["hits"]) == 28
    assert len(call("impact_analysis", target="entry")["impacted"]) == 25
    assert len(call("core_decomposition")["hits"]) == 25
