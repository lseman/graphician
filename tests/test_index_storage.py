"""Vector encoding, file compaction and CLI thread defaults."""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from argparse import Namespace

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.threads import limit_command_threads
from graphician.persistence import store as store_module
from graphician.persistence.embeddings.local import (
    DEFAULT_EMBEDDING_MODEL,
    decode_embedding,
    embedding_layout,
    encode_embedding,
)
from graphician.persistence.store import GraphStore


def legacy(vector):
    return struct.pack(f"<{len(vector)}d", *vector)


@pytest.fixture
def store(tmp_path):
    graph = Graph()
    for name in ("first", "second"):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}"))
    with GraphStore(tmp_path / "graph.db") as opened:
        opened.save_graph(graph)
        yield opened


def bloat(store, megabytes):
    store.conn.execute("CREATE TABLE filler (data BLOB)")
    store.conn.execute("INSERT INTO filler VALUES (zeroblob(?))", (megabytes * 1024 * 1024,))
    store.conn.execute("DROP TABLE filler")
    store.conn.commit()


@pytest.mark.parametrize("size", [1, 2, 3, 4, 384])
def test_formats_are_distinguished_at_every_dimension(size):
    vector = [0.5] * size
    assert embedding_layout(encode_embedding(vector)) == ("<f4", size)
    assert embedding_layout(legacy(vector)) == ("<f8", size)
    assert decode_embedding(encode_embedding(vector)) == decode_embedding(legacy(vector)) == vector


def test_malformed_vectors_are_rejected():
    assert decode_embedding(b"abc") is None
    assert decode_embedding(encode_embedding([1.0])[:-1]) is None


def test_old_and_new_rows_are_searched_together(store):
    store.save_embeddings("m", {"app::first": [1.0, 0.0], "app::second": [0.6, 0.8]})
    store.conn.execute("UPDATE embeddings SET vector=? WHERE node_id="
                       "(SELECT id FROM nodes WHERE qualified_name='app::first')", (legacy([1.0, 0.0]),))
    store.conn.commit()

    def results():
        return store.semantic_search("q", model="m", query_vector=[1.0, 0.0])

    before = results()
    assert [name for name, _ in before] == ["app::first", "app::second"]
    store.compact()
    assert results() == before
    assert {len(row[0]) for row in store.conn.execute("SELECT vector FROM embeddings")} == {9}


def test_compact_shrinks_the_file_and_keeps_the_graph(store):
    bloat(store, 4)
    size = store.db_path.stat().st_size
    assert store.compact() > 3_000_000
    assert store.db_path.stat().st_size < size - 3_000_000
    assert store.load_graph().find_by_qname("app::second") is not None


def test_automatic_compaction_needs_substantial_unused_space(store, monkeypatch):
    bloat(store, 4)
    assert store.compact(only_if_sparse=True) == 0
    monkeypatch.setattr(store_module, "_SPARSE_BYTES", 1024 * 1024)
    assert store.compact(only_if_sparse=True) > 3_000_000
    assert store.compact(only_if_sparse=True) == 0


def test_automatic_compaction_yields_to_another_writer(store, monkeypatch):
    from graphician.interfaces.cli import _compact_if_sparse

    monkeypatch.setattr(store_module, "_SPARSE_BYTES", 1024)
    bloat(store, 1)
    store.conn.execute("PRAGMA busy_timeout=0")
    with GraphStore(store.db_path) as writer:
        writer.conn.execute("BEGIN IMMEDIATE")
        _compact_if_sparse(store)
        writer.conn.rollback()
    assert store.load_graph().node_count() == 2


def test_compact_command(store, tmp_path):
    result = subprocess.run([sys.executable, "-m", "graphician", "--db", str(store.db_path), "compact"],
                            capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["operation"] == "compact"
    missing = tmp_path / "missing.db"
    failed = subprocess.run([sys.executable, "-m", "graphician", "--db", str(missing), "compact"],
                            capture_output=True, text=True, check=False)
    assert failed.returncode == 1
    assert not missing.exists()


@pytest.mark.parametrize(("command", "expected"), [
    ("tool", "1"), ("search", "1"), ("serve", "4"), ("mcp-server", "4"), ("embed", None)])
def test_thread_defaults(monkeypatch, command, expected):
    monkeypatch.setattr(os, "sched_getaffinity", lambda _: set(range(16)), raising=False)
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        monkeypatch.setenv(key, "")
        monkeypatch.delenv(key)
    limit_command_threads(command)
    assert os.environ.get("OMP_NUM_THREADS") == expected
    monkeypatch.setenv("OMP_NUM_THREADS", "7")
    limit_command_threads(command)
    assert os.environ["OMP_NUM_THREADS"] == "7"


def test_embed_command_refreshes_the_built_in_model(store, monkeypatch, capsys):
    monkeypatch.setattr(cli, "build_local_embeddings", lambda *_: pytest.fail("needs sentence-transformers"))
    store.clear_embeddings()
    cli.cmd_embed(Namespace(db=str(store.db_path), model=DEFAULT_EMBEDDING_MODEL))
    assert json.loads(capsys.readouterr().out) == {"model": DEFAULT_EMBEDDING_MODEL, "indexed": 2}
    assert dict(store.embedding_models()) == {DEFAULT_EMBEDDING_MODEL: 2}


@pytest.mark.parametrize("terminal", [True, False])
def test_tool_output_is_indented_only_for_a_terminal(store, monkeypatch, capsys, terminal):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: terminal, raising=False)
    cli.cmd_tool(Namespace(db=str(store.db_path), operation="search", params='{"query": "first"}'))
    output = capsys.readouterr().out
    assert json.loads(output)["operation"] == "search"
    assert (output.count("\n") > 1) is terminal
