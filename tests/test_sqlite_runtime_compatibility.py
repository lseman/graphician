"""Native and Python SQLite handles must share library identity."""

import sqlite3

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response_cached
from graphician.persistence import sqlite_runtime
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("python_identity,native_identity,expected", [
    (("3.50.0", 1234), ("3.50.0", 1234), True),
    (("3.50.0", 1234), ("3.50.0", 5678), False),
    (("3.50.0", 1234), ("3.51.0", 1234), False),
    (None, ("3.50.0", 1234), False),
    (("3.50.0", 1234), None, False),
])
def test_compatibility_requires_version_and_shared_runtime_address(monkeypatch, python_identity, native_identity, expected):
    sqlite_runtime.native_sqlite_compatible.cache_clear()
    monkeypatch.setattr(sqlite_runtime, "_python_sqlite_identity", lambda: python_identity)
    monkeypatch.setattr(sqlite_runtime, "sqlite_runtime_identity",
                        (lambda: native_identity) if native_identity is not None else None)
    try:
        assert sqlite_runtime.native_sqlite_compatible() is expected
    finally:
        sqlite_runtime.native_sqlite_compatible.cache_clear()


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
