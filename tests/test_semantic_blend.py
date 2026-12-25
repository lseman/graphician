"""Learned embeddings influence descriptive ranking without replacing source matches."""

from __future__ import annotations

import pytest

from graphician.analysis.context_pack import build_context_pack
from graphician.analysis.search import semantic_channel
from graphician.analysis.search.search import hybrid_search
from graphician.core import Graph, Node, NodeKind
from graphician.persistence.store import DEFAULT_EMBEDDING_MODEL, GraphStore

QUERY = "rotate encryption keys"
WORDY = "file::src/a.py::first"
MEANT = "file::src/b.py::second"


@pytest.fixture
def store(tmp_path):
    graph = Graph()
    for qname, body in ((WORDY, "rotate encryption keys"), (MEANT, "rotate encryption material")):
        path = qname.split("::")[1]
        graph.add_node(Node.new(NodeKind.FUNCTION, qname).with_source(path, 1, 1).with_source_text(body))
    with GraphStore(tmp_path / "graph.db") as opened:
        opened.save_graph(graph)
        yield opened


@pytest.fixture(autouse=True)
def query_vector(monkeypatch):
    monkeypatch.setattr(semantic_channel, "encode_query", lambda _model, _query: [1.0, 0.0])


def search(store, **options):
    return hybrid_search(store.load_graph(), QUERY, store=store, **options)["results"]


def order(results):
    return [hit["qualified_name"] for hit in results]


def test_learned_match_can_pass_a_symbol_with_more_matching_words(store):
    assert order(search(store)) == [WORDY, MEANT]
    store.save_embeddings("learned", {MEANT: [1.0, 0.0]})
    results = search(store)
    assert order(results) == [MEANT, WORDY]
    assert results[0]["score"] > results[1]["score"]
    assert order(search(store, use_semantic=False)) == [WORDY, MEANT]


def test_source_order_holds_when_both_symbols_match_semantically(store):
    store.save_embeddings("learned", {WORDY: [1.0, 0.0], MEANT: [0.9, 0.1]})
    assert order(search(store)) == [WORDY, MEANT]


def test_hash_embeddings_do_not_reorder_source_matches(store):
    store.save_embeddings(DEFAULT_EMBEDDING_MODEL, {MEANT: [1.0, 0.0]})
    assert order(search(store)) == [WORDY, MEANT]


def test_exact_name_still_leads(store):
    store.save_embeddings("learned", {MEANT: [1.0, 0.0]})
    assert order(hybrid_search(store.load_graph(), WORDY, store=store)["results"])[0] == WORDY


def test_context_pack_keeps_the_blended_order(store):
    store.save_embeddings("learned", {MEANT: [1.0, 0.0]})
    pack = build_context_pack(store.load_graph(), QUERY, store=store)["context_pack"]
    assert [item["qualified_name"] for item in pack] == [MEANT, WORDY]
