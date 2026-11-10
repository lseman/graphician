"""Behavior retrieval uses source text while preserving identifier lookup."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from graphician.analysis.search import hybrid_search
from graphician.analysis.search.content import content_search
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response.search import handle_search
from graphician.persistence.store import GraphStore


def definition(graph, name, body, path="app.py"):
    return graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{path}::{name}")
                         .with_source(path, 1, 8).with_source_text(body))


def test_descriptions_find_behavior_even_when_names_are_uninformative():
    graph = Graph()
    wanted = definition(graph, "perform", 'def perform():\n    """Rotate encryption keys before expiry."""\n    rotate()')
    definition(graph, "encryption_key_events", 'def encryption_key_events():\n    """Print diagnostic events."""\n    pass')
    result = hybrid_search(graph, "where are encryption keys rotated", limit=1)
    assert result["results"][0]["id"] == wanted.value
    assert "source_match" in result["results"][0]["reasons"]


def test_body_terms_are_stemmed_and_camel_identifiers_split():
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    validatePaymentCredentials()\n    pass")
    result = hybrid_search(graph, "validating payment credentials", limit=1)
    assert result["results"][0]["id"] == wanted.value


def test_search_tool_preserves_camel_case_source_query():
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    validatePaymentCredentials()")
    for params in ({"query": "  validatePaymentCredentials  "},
                   {"target": "validatePaymentCredentials"}):
        result = handle_search(graph, params)
        assert result["hits"][0]["id"] == wanted.value
        assert "source_match" in result["hits"][0]["reasons"]


def test_search_tool_preserves_camel_case_query_with_persisted_index(tmp_path):
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    validatePaymentCredentials()")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        result = handle_search(store.load_graph(), {"query": "validatePaymentCredentials"}, store=store)
    assert result["hits"][0]["id"] == wanted.value


def test_exact_symbol_lookup_wins_over_repeated_body_mentions():
    graph = Graph()
    wanted = definition(graph, "TokenBucket", "def TokenBucket():\n    return 1")
    definition(graph, "documentation", "TokenBucket " * 200)
    result = hybrid_search(graph, "TokenBucket", limit=1)
    assert result["results"][0]["id"] == wanted.value


def test_single_concept_falls_back_to_body_retrieval_without_name_hits():
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    # pagination\n    return 1")
    assert hybrid_search(graph, "pagination", limit=1)["results"][0]["id"] == wanted.value


def test_content_cache_refreshes_for_add_remove_and_metadata_merge():
    graph = Graph()
    definition(graph, "unrelated", "def unrelated():\n    return 1")
    assert not content_search(graph, "rotate encryption")
    first_index = graph._content_search_index
    wanted = definition(graph, "perform", "def perform():\n    # rotate encryption keys\n    pass")
    assert content_search(graph, "rotate encryption")[0][0] == wanted
    assert graph._content_search_index is not first_index
    graph.remove_node(wanted)
    assert not content_search(graph, "rotate encryption")
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::new.py::opaque").with_source("new.py", 1, 2))
    assert not content_search(graph, "archive retention")
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::new.py::opaque")
                   .with_source_text("archive retention policy"))
    assert content_search(graph, "archive retention")


def test_content_index_excludes_synthetic_variables_and_quotes_fts_literals():
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    # NEAR operator spelling\n    pass")
    graph.add_node(Node.new(NodeKind.VARIABLE, "var::noise").with_source("app.py", 1, 2)
                   .with_source_text("NEAR operator spelling " * 100))
    assert [nid for nid, _ in content_search(graph, '"NEAR" operator')] == [wanted]
    assert content_search(graph, "' () -") == []


def test_cached_content_queries_work_across_threads():
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    # archive retention policy\n    pass")
    content_search(graph, "archive retention")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: content_search(graph, "archive retention"), range(12)))
    assert all(result[0][0] == wanted for result in results)


def test_persisted_tool_search_uses_the_same_source_retrieval(tmp_path):
    graph = Graph()
    definition(graph, "perform", "def perform():\n    # rotate encryption keys\n    pass")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        restored = store.load_graph()
        public = hybrid_search(restored, "rotate encryption keys", store=store)
        tool = handle_search(restored, {"query": "rotate encryption keys", "limit": 20}, store)
        assert public["results"] == tool["hits"]
        assert tool["hits"][0]["qualified_name"] == "file::app.py::perform"


def test_descriptive_search_skips_symbol_edit_distance(monkeypatch):
    graph = Graph()
    wanted = definition(graph, "perform", "def perform():\n    # rotate encryption keys\n    pass")
    definition(graph, "encryption_events", "def encryption_events():\n    return 1")

    def unexpected_fuzzy(*_args):
        raise AssertionError("descriptive retrieval must not compare sentence edit distances")

    monkeypatch.setattr("graphician.analysis.search.trigram_index._fuzzy_score", unexpected_fuzzy)
    result = hybrid_search(graph, "where are encryption keys rotated", limit=1)
    assert result["results"][0]["id"] == wanted.value
