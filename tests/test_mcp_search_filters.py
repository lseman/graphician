import json

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.transport.mcp import GraphicianMCP
from graphician.persistence.store import GraphStore


def test_combined_search_filters_are_applied_before_limit(tmp_path):
    db = tmp_path / "graph.db"
    graph = Graph()
    for i in range(61):
        kind = NodeKind.CLASS if i >= 58 else NodeKind.FUNCTION
        source = "lib.rs" if i == 58 else "src/lib.py"
        graph.add_node(Node.new(kind, f"app::alpha{i}").with_source(source, 1, 2))
    with GraphStore(db) as store:
        store.save_graph(graph)
    server = GraphicianMCP(str(db))

    def search(**filters):
        request = {"name": "search_graph", "arguments": {"query": "alpha", **filters}}
        reply = server._handle_tool_call(request, 1)
        return json.loads(reply["result"]["content"][0]["text"])

    hits = search(label="class", file_pattern="src/*.py", name_pattern="^alpha60$", limit=1)["hits"]
    assert [hit["name"] for hit in hits] == ["alpha60"]
    assert search(label="function", file_pattern="*.rs")["hits"] == []
    assert search(label="class", file_pattern="*.rs")["hits"][0]["name"] == "alpha58"
    assert "error" in search(name_pattern="[")
