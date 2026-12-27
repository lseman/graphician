"""The persistent-embedding channel fuses into hybrid_search when present."""

from __future__ import annotations

import pytest

from graphician.analysis.search import semantic_channel
from graphician.analysis.search.search import hybrid_search
from graphician.analysis.search.semantic_channel import encode_query, semantic_ranking
from graphician.core import Graph, Node, NodeKind
from graphician.persistence.embeddings.local import semantic_embedding
from graphician.persistence.store import DEFAULT_EMBEDDING_MODEL, GraphStore


def _graph_with(*qnames: str) -> Graph:
    graph = Graph()
    for qname in qnames:
        graph.add_node(Node.new(NodeKind.FUNCTION, qname))
    return graph


def test_embedding_models_lists_models_with_counts(tmp_path):
    graph = _graph_with("app::first", "app::second", "app::third")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("model-a", {"app::first": [1.0, 0.0]})
        store.save_embeddings("model-b", {"app::second": [1.0, 0.0], "app::third": [0.0, 1.0]})
        assert store.embedding_models() == [("model-a", 1), ("model-b", 2)]


def test_semantic_search_numpy_scores_filter_threshold_and_order(tmp_path):
    graph = _graph_with("a::one", "a::two", "a::three", "a::four")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("m", {
            "a::one": [1.0, 0.0],
            "a::two": [0.6, 0.8],
            "a::three": [0.0, 1.0],   # orthogonal: below threshold
            "a::four": [0.0, 0.0],    # zero norm: scores 0.0, never NaN
        })
        rows = store.semantic_search("q", query_vector=[1.0, 0.0], model="m")
    assert [qname for qname, _ in rows] == ["a::one", "a::two"]
    assert rows[0][1] == pytest.approx(1.0)
    assert rows[1][1] == pytest.approx(0.6, abs=1e-6)


def test_semantic_search_chunking_preserves_results(tmp_path, monkeypatch):
    import graphician.persistence.embedding_store as store_mod

    graph = _graph_with(*[f"n::{i}" for i in range(5)])
    vectors = {f"n::{i}": [float(i), 1.0] for i in range(5)}
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("m", vectors)
        query_vector = [1.0, 0.0]
        single = store.semantic_search("q", query_vector=query_vector, model="m")
        with monkeypatch.context() as patch:
            patch.setattr(store_mod, "_EMBEDDING_SCORE_CHUNK", 1)
            chunked = store.semantic_search("q", query_vector=query_vector, model="m")
    assert single and chunked == single


def test_encode_query_hash_model_matches_local_encoder():
    assert encode_query(DEFAULT_EMBEDDING_MODEL, "some query") == semantic_embedding("some query")


def test_encode_query_learned_unavailable_returns_none(monkeypatch):
    import graphician.persistence.embeddings.learned as learned_mod

    def boom(model_name: str):
        raise ImportError("sentence-transformers not installed")

    monkeypatch.setattr(learned_mod, "get_encoder", boom)
    assert encode_query("all-MiniLM-L6-v2", "query") is None


def test_semantic_ranking_empty_without_embeddings(tmp_path):
    graph = _graph_with("app::first")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        assert semantic_ranking(graph, store, "anything", limit=5) == []


def test_semantic_ranking_returns_hits_with_reason(tmp_path):
    graph = _graph_with("app::first", "app::second")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
            "app::first": semantic_embedding("database transaction rollback"),
            "app::second": semantic_embedding("render user interface"),
        })
        hits = semantic_ranking(graph, store, "database transaction rollback", limit=5)
    assert hits[0].node.qualified_name == "app::first"
    assert hits[0].score == pytest.approx(1.0)
    assert all("semantic_match" in hit.reasons for hit in hits)


def test_semantic_ranking_prefers_learned_model_first(tmp_path, monkeypatch):
    graph = _graph_with("app::first", "app::second")
    calls: list[str] = []

    def fake_encode(model: str, query: str):
        calls.append(model)
        return [1.0, 0.0] if model == "learned-model" else None

    monkeypatch.setattr(semantic_channel, "encode_query", fake_encode)
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("learned-model", {
            "app::first": [1.0, 0.0], "app::second": [0.0, 1.0],
        })
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {"app::first": semantic_embedding("x")})
        hits = semantic_ranking(graph, store, "query", limit=5)
    assert calls == ["learned-model"]  # served on first success; hash never tried
    assert [hit.node.qualified_name for hit in hits] == ["app::first"]


def test_semantic_ranking_falls_back_to_hash_when_learned_unencodable(tmp_path, monkeypatch):
    graph = _graph_with("app::first", "app::second")

    def fake_encode(model: str, query: str):
        return semantic_embedding(query) if model == DEFAULT_EMBEDDING_MODEL else None

    monkeypatch.setattr(semantic_channel, "encode_query", fake_encode)
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("learned-model", {"app::first": [1.0, 0.0]})
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
            "app::second": semantic_embedding("render user interface"),
        })
        hits = semantic_ranking(graph, store, "render user interface", limit=5)
    assert [hit.node.qualified_name for hit in hits] == ["app::second"]


def test_hybrid_search_includes_semantic_hits(tmp_path):
    graph = _graph_with("app::first", "app::second")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
            "app::first": semantic_embedding("database transaction rollback"),
            "app::second": semantic_embedding("render user interface"),
        })
        # No lexical channel can match this query against these qualified names.
        result = hybrid_search(graph, "database transaction rollback", limit=5, store=store)
    qnames = [row["qualified_name"] for row in result["results"]]
    assert "app::first" in qnames
    reasons = next(row["reasons"] for row in result["results"]
                   if row["qualified_name"] == "app::first")
    assert "semantic_match" in reasons


def test_hybrid_search_use_semantic_false_skips_channel(tmp_path):
    graph = _graph_with("app::first", "app::second")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {
            "app::first": semantic_embedding("database transaction rollback"),
        })
        result = hybrid_search(graph, "database transaction rollback", limit=5,
                               store=store, use_semantic=False)
    assert all("semantic_match" not in row["reasons"] for row in result["results"])


def test_retired_embeddings_schema_is_rejected_without_changing_data(tmp_path):
    import sqlite3

    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE nodes (
            id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL,
            qualified_name TEXT NOT NULL UNIQUE, source_uri TEXT,
            line_start INTEGER, line_end INTEGER,
            properties TEXT NOT NULL DEFAULT '{}', valid_from TEXT,
            valid_to TEXT, source_text TEXT
        );
        CREATE TABLE embeddings (
            node_id INTEGER PRIMARY KEY REFERENCES nodes(id),
            model TEXT NOT NULL, vector BLOB NOT NULL
        );
    """)
    conn.execute(
        "INSERT INTO nodes (id, kind, name, qualified_name) VALUES (1, 'function', 'first', 'app::first')"
    )
    conn.execute("INSERT INTO embeddings VALUES (1, 'legacy-model', ?)", (b"\x00" * 16,))
    conn.commit()
    conn.close()

    from graphician.persistence.store import IncompatibleDatabaseError
    with pytest.raises(IncompatibleDatabaseError, match="fresh index"):
        GraphStore(db_path)
    with sqlite3.connect(db_path) as verify:
        assert verify.execute("SELECT model FROM embeddings").fetchall() == [("legacy-model",)]


def test_full_save_preserves_embeddings_for_surviving_symbols(tmp_path):
    graph = _graph_with("app::first")
    with GraphStore(tmp_path / "g.db") as store:
        store.save_graph(graph)
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {"app::first": semantic_embedding("alpha")})
        store.save_embeddings("learned-model", {"app::first": [1.0, 0.0]})
        # A full save used to crash here with FOREIGN KEY constraint failed,
        # then wiped every learned index; now it re-keys embeddings by
        # qualified name so surviving symbols keep their vectors.
        store.save_graph(graph)
        assert dict(store.embedding_models()) == {
            DEFAULT_EMBEDDING_MODEL: 1,
            "learned-model": 1,
        }
        assert "app::first" in store.load_embeddings("learned-model")


def test_incremental_update_rebuilds_hash_when_models_coexist(tmp_path):
    graph = _graph_with("app::first")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {"app::first": semantic_embedding("alpha")})
        store.save_embeddings("learned-model", {"app::first": [1.0, 0.0]})

        updated = _graph_with("app::first")
        _, node = next(iter(updated.nodes()))
        node.with_source_text("beta version")
        store.save_graph_incremental(updated)

        # The hash model is maintained incrementally even though a learned
        # model also exists; the learned row for the changed node stays
        # invalidated until `graphician embed` runs again.
        rebuilt = store.load_embeddings(DEFAULT_EMBEDDING_MODEL)
        assert "app::first" in rebuilt, "hash embeddings were not rebuilt"
        assert store.load_embeddings("learned-model") == {}


def test_embeddable_source_texts_covers_nodes_without_source_text():
    from graphician.persistence.embeddings import embeddable_source_texts
    from graphician.persistence.embeddings.local import embedding_source_text

    graph = Graph()
    with_text = Node.new(NodeKind.FUNCTION, "app::with_text")
    with_text.source_text = "def with_text(): pass"
    graph.add_node(with_text)
    graph.add_node(Node.new(NodeKind.CLASS, "app::no_text"))
    graph.add_node(Node.new(NodeKind.FUNCTION, "call::placeholder"))

    texts = embeddable_source_texts(graph)
    assert set(texts) == {"app::with_text", "app::no_text"}
    assert texts["app::no_text"] == embedding_source_text(
        "class", "no_text", "app::no_text", None, None
    )
    assert texts["app::with_text"].endswith("def with_text(): pass")


def test_encode_query_memoizes_repeated_queries():
    from graphician.analysis.search.semantic_channel import _encode_query_cached

    _encode_query_cached.cache_clear()
    first = encode_query(DEFAULT_EMBEDDING_MODEL, "memoized query")
    second = encode_query(DEFAULT_EMBEDDING_MODEL, "memoized query")
    assert first == second
    assert _encode_query_cached.cache_info().hits >= 1


def test_semantic_search_matrix_cache_invalidated_on_writes(tmp_path):
    graph = _graph_with("n::one", "n::two")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("m", {"n::one": [1.0, 0.0], "n::two": [0.0, 1.0]})
        first = store.semantic_search("q", query_vector=[1.0, 0.0], model="m")
        assert first and first[0][0] == "n::one"
        # Second call serves from the decoded-matrix cache; results identical.
        assert store.semantic_search("q", query_vector=[1.0, 0.0], model="m") == first
        # A write must invalidate: clearing the model empties subsequent searches.
        store.clear_embeddings("m")
        assert store.semantic_search("q", query_vector=[1.0, 0.0], model="m") == []
        # Re-saving repopulates and serves fresh data (no stale cache).
        store.save_embeddings("m", {"n::two": [0.0, 1.0]})
        again = store.semantic_search("q", query_vector=[0.0, 1.0], model="m")
        assert [qname for qname, _ in again] == ["n::two"]


def test_semantic_search_cached_dimension_mismatch_raises(tmp_path):
    graph = _graph_with("n::one")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.save_embeddings("m", {"n::one": [1.0, 0.0]})
        store.semantic_search("q", query_vector=[1.0, 0.0], model="m")  # builds cache
        with pytest.raises(ValueError, match="dimension"):
            store.semantic_search("q", query_vector=[1.0, 0.0, 0.0], model="m")


def test_model_names_follow_transaction_visibility_without_counting(tmp_path):
    graph = _graph_with("a", "b")
    with GraphStore(tmp_path / "models.db") as store:
        store.save_graph(graph)
        assert store.embedding_model_names() == []
        for model in ("z", "a", "A", "mødel"):
            store.save_embeddings(model, {"a": [1.0], "b": [1.0]})
        expected = ["A", "a", "mødel", "z"]
        assert store.embedding_model_names() == expected
        store.conn.execute("DELETE FROM embeddings WHERE model='a'")
        assert store.embedding_model_names() == ["A", "mødel", "z"]
        store.conn.rollback()
        assert store.embedding_model_names() == expected
        store.clear_embeddings()
        assert store.embedding_model_names() == []


@pytest.mark.parametrize("block_size", [1, 3, 5, 4096])
def test_semantic_cutoff_keeps_earliest_qualified_names_across_blocks(tmp_path, monkeypatch, block_size):
    from graphician.persistence import embedding_store

    monkeypatch.setattr(embedding_store, "_EMBEDDING_SCORE_CHUNK", block_size)
    names = [f"app::f{i:02}" for i in reversed(range(30))]
    with GraphStore(tmp_path / "ties.db") as store:
        store.save_graph(_graph_with(*names))
        vectors = {name: [3.0, 4.0] for name in names}
        vectors["app::f00"] = [0.0, 0.0]
        vectors["app::f01"] = [-1.0, 0.0]
        vectors["app::f29"] = [1.0, 0.0]
        store.save_embeddings("m", vectors)
        results = store.semantic_search("q", 4, model="m", query_vector=[1.0, 0.0])
        assert [name for name, _ in results] == ["app::f29", "app::f02", "app::f03", "app::f04"]
        assert [score for _, score in results] == pytest.approx([1.0, 0.6, 0.6, 0.6])
