"""Native and Python SQLite handles must share library identity."""

import sqlite3

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response_cached
from graphician.persistence.store import GraphStore


def test_default_persistence_survives_simultaneous_python_handles(tmp_path):
    database = tmp_path / "graph.db"
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "original"))
    with GraphStore(database) as store:
        store.save_graph(graph)
    reader = sqlite3.connect(database)
    writer = GraphStore(database)
    try:
        reader.execute("BEGIN")
        assert reader.execute("SELECT count(*) FROM nodes").fetchone()[0] == 1
        assert tool_response_cached(str(database), "status", {"no_hints": True})["nodes"] == 1
        graph.add_node(Node.new(NodeKind.FUNCTION, "added"))
        writer.save_graph(graph)
        assert tool_response_cached(str(database), "status", {"no_hints": True})["nodes"] == 2
        assert reader.execute("SELECT count(*) FROM nodes").fetchone()[0] == 1
        assert writer._conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        reader.close()
        writer.close()
