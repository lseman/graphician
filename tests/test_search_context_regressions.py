"""Regression cases for warm search correctness and bounded agent context."""

from __future__ import annotations

import json

from graphician.analysis.search import hybrid_search
from graphician.analysis.search.trigram_index import _compute_idf
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.evaluation import _search
from graphician.interfaces.cli.response import _apply_guardrails, _minimal_context
from graphician.interfaces.cli.response.search import handle_search
from graphician.persistence.store import GraphStore


def definition(graph, name):
    return graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}").with_source("app.py", 1, 3))


def test_idf_is_independent_of_query_order():
    graph = Graph()
    definition(graph, "alpha")
    definition(graph, "beta")
    definition(graph, "beta_again")
    _compute_idf(graph, ["alpha"])
    warmed = _compute_idf(graph, ["beta"])
    del graph._idf_cache
    assert warmed == _compute_idf(graph, ["beta"])


def test_search_cache_tracks_add_merge_rename_and_remove():
    graph = Graph()
    original = definition(graph, "original")
    hybrid_search(graph, "original")
    added = definition(graph, "new_symbol")
    assert hybrid_search(graph, "new_symbol")["results"][0]["id"] == added.value
    graph.rename_node(original, "app::renamed", "renamed")
    assert hybrid_search(graph, "renamed")["results"][0]["id"] == original.value
    assert not hybrid_search(graph, "original")["results"]
    graph.add_node(Node.new(NodeKind.FUNCTION, "app::renamed").with_property("category", "quux"))
    assert "quux" in graph.node(original).properties["category"]
    # The trigram index includes properties, even if name scoring does not.
    from graphician.analysis.search.trigram_index import _get_trigram_index

    assert "quu" in _get_trigram_index(graph)["postings"]
    graph.remove_node(added)
    assert not hybrid_search(graph, "new_symbol")["results"]


def test_definitions_survive_candidate_truncation():
    graph = Graph()
    expected = definition(graph, "PipelineBuilder")
    for index in range(100):
        graph.add_node(Node.new(NodeKind.VARIABLE, f"var::{index}::pipeline"))
    result = hybrid_search(graph, "pipeline", limit=1)
    assert result["results"][0]["id"] == expected.value
    assert hybrid_search(graph, "pipeline", limit=0)["results"] == []


def test_context_limits_edges_tokens_and_endpoints():
    graph = Graph()
    ids = [definition(graph, f"fn_{index}") for index in range(30)]
    for source in ids:
        for destination in ids:
            graph.add_edge(source, destination, Edge.extracted(EdgeKind.CALLS))
    params = {"target": "app::fn_0", "limit": 5, "max_edges": 3, "token_budget": 1000}
    result = _minimal_context(graph, params)
    result = _apply_guardrails(result, graph, params, "standard")
    names = {node["qualified_name"] for node in result["nodes"]}
    assert len(names) == 5
    assert len(result["edges"]) == 3
    assert result["truncated"]
    assert result["truncation_reasons"] == ["edge_limit", "node_limit"]
    assert all(edge["source"] in names and edge["target"] in names for edge in result["edges"])
    assert len({tuple(edge.values()) for edge in result["edges"]}) == 3
    tight = _minimal_context(graph, {**params, "token_budget": 100})
    estimated = sum((len(json.dumps(record).encode()) + 3) // 4
                    for record in tight["nodes"] + tight["edges"])
    assert estimated == tight["used_tokens"] <= 100
    assert "token_budget" in tight["truncation_reasons"]
    assert _minimal_context(graph, {**params, "token_budget": 0})["nodes"] == []


def test_evaluation_and_tools_use_public_search_with_bm25(tmp_path):
    graph = Graph()
    definition(graph, "helper")
    graph.add_node(Node.new(NodeKind.FUNCTION, "app::other")
                   .with_source("app.py", 4, 6).with_source_text("other"))
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        store.rebuild_fts()
        public = hybrid_search(graph, "other", store=store)
        assert public["results"][0]["qualified_name"] == "app::other"
        assert "bm25_match" in public["results"][0]["reasons"]
        assert _search(store, "other", 20, graph) == [
            hit["qualified_name"] for hit in public["results"]
        ]
        assert handle_search(graph, {"query": "other"}, store)["hits"] == public["results"]
    assert hybrid_search(graph, "hlpr")["results"][0]["qualified_name"] == "app::helper"
