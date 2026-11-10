"""Cached queries observe committed WAL updates and concurrent rebuilds."""

import os
import sqlite3

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli import response
from graphician.persistence import store as persistence
from graphician.persistence.store import GraphStore


@pytest.fixture(autouse=True)
def one_sqlite_driver(monkeypatch):
    """Isolate the cache protocol from separate native/Python SQLite handles."""
    monkeypatch.setattr(persistence, "save_graph_sqlite", None)
    monkeypatch.setattr(persistence, "load_graph_sqlite", None)


def graph_with_nodes(count):
    graph = Graph()
    for number in range(count):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"file::main.py::run{number}"))
    return graph


def save(database, count):
    with GraphStore(database) as store:
        store.save_graph(graph_with_nodes(count))


def status(database):
    return response.tool_response_cached(str(database), "status", {"no_hints": True})["nodes"]


def test_cached_query_observes_wal_commit_with_unchanged_main_database(tmp_path, monkeypatch):
    monkeypatch.setattr(persistence, "save_graph_sqlite", None)
    database = tmp_path / "graph.db"
    save(database, 1)
    reader = sqlite3.connect(database)
    writer = GraphStore(database)
    try:
        reader.execute("BEGIN")
        assert reader.execute("SELECT count(*) FROM nodes").fetchone()[0] == 1
        assert status(database) == 1
        before = database.stat().st_mtime_ns
        writer.save_graph(graph_with_nodes(2))
        assert database.stat().st_mtime_ns == before
        assert status(database) == 2
        writer.save_graph(graph_with_nodes(3))
        assert status(database) == 3
        assert reader.execute("SELECT count(*) FROM nodes").fetchone()[0] == 1
    finally:
        reader.close()
        writer.close()


def test_cached_query_observes_atomic_replacement_with_preserved_mtime(tmp_path):
    database = tmp_path / "graph.db"
    replacement = tmp_path / "replacement.db"
    save(database, 1)
    assert status(database) == 1
    previous = database.stat()
    save(replacement, 2)
    os.utime(replacement, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    os.replace(replacement, database)
    assert database.stat().st_mtime_ns == previous.st_mtime_ns
    assert status(database) == 2


def test_graph_changed_during_load_is_not_cached_under_new_database_stamp(tmp_path, monkeypatch):
    database = tmp_path / "graph.db"
    save(database, 1)
    original = GraphStore.load_graph
    changed = False
    writer = GraphStore(database)

    def load_then_replace(store):
        nonlocal changed
        graph = original(store)
        if not changed:
            changed = True
            writer.save_graph(graph_with_nodes(2))
            writer._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return graph

    monkeypatch.setattr(GraphStore, "load_graph", load_then_replace)
    try:
        assert status(database) == 1  # The completed read is a valid older snapshot.
        assert status(database) == 2
    finally:
        writer.close()


def test_unchanged_queries_reuse_cache_across_empty_wal_lifetimes(tmp_path, monkeypatch):
    database = tmp_path / "graph.db"
    save(database, 1)
    original = GraphStore.load_graph
    loads = 0

    def counted_load(store):
        nonlocal loads
        loads += 1
        return original(store)

    monkeypatch.setattr(GraphStore, "load_graph", counted_load)
    assert status(database) == 1
    assert status(database) == 1
    assert loads == 1


def test_cache_eviction_releases_old_graph_and_keeps_recent_queries(tmp_path, monkeypatch):
    import gc
    import weakref
    from collections import OrderedDict

    monkeypatch.setattr(response, "_CACHE_CAPACITY", 2)
    monkeypatch.setattr(response, "_cache_data", OrderedDict())
    databases = [tmp_path / f"graph{count}.db" for count in (1, 2, 3)]
    for count, database in enumerate(databases, 1):
        save(database, count)
    original = GraphStore.load_graph
    loaded = []
    references = {}

    def recorded_load(store):
        graph = original(store)
        loaded.append(store.db_path)
        references[store.db_path] = weakref.ref(graph)
        return graph

    monkeypatch.setattr(GraphStore, "load_graph", recorded_load)
    first, second, third = databases
    assert status(first) == 1
    assert status(second) == 2
    assert status(first) == 1
    assert status(third) == 3
    gc.collect()
    assert references[second]() is None
    assert status(first) == 1
    assert loaded == [first, second, third]
    assert status(second) == 2
    assert loaded == [first, second, third, second]


def test_stale_graph_is_released_even_when_reloading_fails(tmp_path, monkeypatch):
    import gc
    import weakref
    from collections import OrderedDict

    monkeypatch.setattr(response, "_cache_data", OrderedDict())
    database = tmp_path / "graph.db"
    save(database, 1)
    assert status(database) == 1
    reference = weakref.ref(response._load_cached(str(database)))
    save(database, 2)

    def unavailable(_store):
        raise RuntimeError("reload unavailable")

    monkeypatch.setattr(GraphStore, "load_graph", unavailable)
    with pytest.raises(RuntimeError, match="reload unavailable"):
        status(database)
    gc.collect()
    assert reference() is None


def test_file_symlink_queries_observe_the_target_databases_wal(tmp_path):
    database = tmp_path / "graph.db"
    alias = tmp_path / "alias.db"
    save(database, 1)
    alias.symlink_to(database)
    reader = sqlite3.connect(database)
    writer = GraphStore(database)
    try:
        reader.execute("BEGIN")
        reader.execute("SELECT count(*) FROM nodes").fetchone()
        assert status(alias) == 1
        before = database.stat().st_mtime_ns
        writer.save_graph(graph_with_nodes(2))
        assert database.stat().st_mtime_ns == before
        assert status(alias) == 2
    finally:
        reader.close()
        writer.close()
