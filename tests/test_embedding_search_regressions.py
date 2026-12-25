"""Embedding retrieval must compare vectors from one encoder only."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.persistence.embeddings.local import semantic_embedding
from graphician.persistence.store import DEFAULT_EMBEDDING_MODEL, GraphStore


def store_with_nodes(tmp_path):
    graph = Graph()
    for name in ("first", "second", "third"):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}"))
    store = GraphStore(tmp_path / "graph.db")
    store.save_graph(graph)
    return store


def test_hash_embeddings_keep_automatic_local_query_encoding(tmp_path):
    with store_with_nodes(tmp_path) as store:
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
            "app::first": semantic_embedding("database transaction"),
            "app::second": semantic_embedding("render user interface"),
        })
        assert store.semantic_search("database transaction", limit=1)[0][0] == "app::first"


def test_learned_embeddings_require_matching_query_vector(tmp_path):
    with store_with_nodes(tmp_path) as store:
        store.save_embeddings("learned-model", {
            "app::first": [1.0, 0.0], "app::second": [0.0, 1.0],
        })
        with pytest.raises(ValueError, match="same encoder"):
            store.semantic_search("query")
        assert store.semantic_search("query", query_vector=[1.0, 0.0]) == [("app::first", 1.0)]
        with pytest.raises(ValueError, match="dimension"):
            store.semantic_search("query", query_vector=[1.0, 0.0, 0.0])
        with pytest.raises(ValueError, match="finite"):
            store.semantic_search("query", query_vector=[float("nan"), 0.0])


def test_mixed_models_require_selection_and_never_cross_spaces(tmp_path):
    with store_with_nodes(tmp_path) as store:
        store.save_embeddings("model-a", {"app::first": [1.0, 0.0]})
        store.save_embeddings("model-b", {"app::second": [1.0, 0.0], "app::third": [0.0, 1.0]})
        with pytest.raises(ValueError, match="specify model"):
            store.semantic_search("query", query_vector=[1.0, 0.0])
        assert store.semantic_search("query", query_vector=[1.0, 0.0], model="model-a") == [
            ("app::first", 1.0)
        ]
        assert store.semantic_search("query", query_vector=[1.0, 0.0], model="model-b") == [
            ("app::second", 1.0)
        ]


def test_full_save_preserves_embeddings_for_surviving_symbols(tmp_path):
    """A full save re-keys embeddings by qualified name, not by stale node id."""
    with store_with_nodes(tmp_path) as store:
        store.save_embeddings("model-a", {
            "app::first": [1.0, 0.0],
            "app::second": [0.0, 1.0],
            "app::third": [1.0, 1.0],
        })
        assert store.embedding_models() == [("model-a", 3)]

        # Rebuild the graph without "second" and with a new symbol.
        graph = Graph()
        for name in ("first", "third", "fourth"):
            graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}"))
        store.save_graph(graph)

        rows = store._conn.execute(
            "SELECT n.qualified_name FROM embeddings e JOIN nodes n ON n.id = e.node_id"
        ).fetchall()
        assert {row["qualified_name"] for row in rows} == {"app::first", "app::third"}
        # Vectors must point at the NEW node ids and survive intact.
        assert store.semantic_search("query", query_vector=[1.0, 0.0], model="model-a")


def test_motif_cli_uses_builtin_dispatch(tmp_path):
    with store_with_nodes(tmp_path) as store:
        db_path = str(store.db_path)
    result = subprocess.run(
        [sys.executable, "-m", "graphician", "--db", db_path, "motifs", "--built-in", "diamond"],
        capture_output=True, text=True, check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["operation"] == "motifs"
    assert payload["built_in"] == "diamond"
    assert payload["match_count"] == 0


def test_committed_matrix_reuse_and_invalidation(tmp_path):
    from graphician.persistence.embeddings.local import encode_embedding

    def search(store):
        return store.semantic_search("query", model="m", query_vector=[1.0, 0.0])

    with store_with_nodes(tmp_path) as first:
        first.save_embeddings("m", {"app::first": [1.0, 0.0]})
        first.prepare_search()
        assert search(first) == [("app::first", 1.0)]
        with GraphStore(first.db_path) as other:
            assert search(other) == [("app::first", 1.0)]
            assert first._embedding_cache()["m"] is other._embedding_cache()["m"]
            other.conn.execute("UPDATE embeddings SET vector=?", (encode_embedding([0.0, 1.0]),))
            assert search(other) == []
            assert search(first) == [("app::first", 1.0)]
            other.conn.rollback()
            assert search(other) == [("app::first", 1.0)]
            other.conn.execute("INSERT OR IGNORE INTO embeddings SELECT id, 'm', ? FROM nodes "
                               "WHERE qualified_name='app::second'", (encode_embedding([1.0, 0.0]),))
            other.conn.commit()
            assert search(first) == [("app::first", 1.0), ("app::second", 1.0)]
            other.conn.execute("UPDATE nodes SET qualified_name='app::renamed' "
                               "WHERE qualified_name='app::first'")
            other.conn.commit()
            other.prepare_search()
            assert search(first) == [("app::renamed", 1.0), ("app::second", 1.0)]
            other.conn.execute("DELETE FROM embeddings")
            other.conn.commit()
            assert search(first) == []
