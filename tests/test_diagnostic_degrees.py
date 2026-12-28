from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.analysis import diagnostics_json
from graphician.persistence.store import GraphStore


def test_diagnostics_count_thresholds_independently_of_sample_limit(tmp_path):
    db = str(tmp_path / "graph.db")
    graph = Graph()
    hub = graph.add_node(Node.new(NodeKind.FUNCTION, "hub"))
    for i in range(51):
        leaf = graph.add_node(Node.new(NodeKind.FUNCTION, f"leaf{i}"))
        graph.add_edge(hub, leaf, Edge.extracted(EdgeKind.CALLS))
        if i in (0, 49):
            with GraphStore(db) as store:
                store.save_graph(graph)
            assert diagnostics_json(db)["health"] == "healthy"
    for i in range(101):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"isolated{i}"))
    with GraphStore(db) as store:
        store.save_graph(graph)
    result = diagnostics_json(db, limit=0)
    warnings = {warning["kind"]: warning["message"] for warning in result["warnings"]}
    assert warnings["high_degree_nodes"].startswith("1 ")
    assert warnings["dead_code"].startswith("101 ")
