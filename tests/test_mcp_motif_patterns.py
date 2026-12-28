from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.transport.mcp import GraphicianMCP
from graphician.persistence.store import GraphStore


def test_mcp_motif_selection_and_default(tmp_path):
    graph = Graph()
    nodes = [graph.add_node(Node.new(NodeKind.CLASS, str(i))) for i in range(4)]
    for a, b in ((0, 1), (0, 2), (1, 3), (2, 3)):
        graph.add_edge(nodes[a], nodes[b], Edge.extracted(EdgeKind.INHERITS))
    db = tmp_path / "graph.db"
    with GraphStore(db) as store:
        store.save_graph(graph)
    server = GraphicianMCP(str(db))
    assert server._dispatch_tool("motifs", {})["built_in"] == "diamond"
    assert server._dispatch_tool("motifs", {"pattern": "diamond"})["match_count"] > 0
    for pattern in ("ffl", "bi-fan"):
        assert server._dispatch_tool("motifs", {"pattern": pattern})["match_count"] == 0
    graph.add_edge(nodes[0], nodes[3], Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(nodes[2], nodes[1], Edge.extracted(EdgeKind.CALLS))
    with GraphStore(db) as store:
        store.save_graph(graph)
    for pattern in ("ffl", "bi-fan"):
        result = server._dispatch_tool("motifs", {"pattern": pattern})
        assert result["built_in"] == pattern
        assert result["match_count"] > 0
