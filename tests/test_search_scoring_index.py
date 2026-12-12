"""The fast scoring index must preserve full-scan scores and IDF semantics."""

import math

import pytest

from graphician.analysis.search import trigram_index as search
from graphician.analysis.search.vocabulary import _strip_diacritics
from graphician.core import Graph, Node, NodeKind


def fixture_graph():
    graph = Graph()
    for index in range(120):
        name = ("CacheManager", "resolve_call", "CaféParser", "perform", "HTTP2Client")[index % 5]
        graph.add_node(Node.new(NodeKind.FUNCTION, f"file::module_{index}.py::{name}")
                       .with_source(f"src/group_{index % 7}/module_{index}.py", 1, 4)
                       .with_property("category", "opaque metadata " * 10))
    graph.remove_node(next(graph.nodes())[0])  # IDs need not be dense.
    return graph


@pytest.mark.parametrize("query", ["cache", "CacheManager", "resolve call", "café", "http",
                                   "src", "group 3", "module 119", "zzmissing", "ca", "()"])
def test_indexed_scoring_matches_full_scan(query, monkeypatch):
    graph = fixture_graph()
    indexed = search._score_tiered(graph, query, limit=200)
    monkeypatch.setattr(search, "_trigram_candidates", lambda *_args, **_kwargs: None)
    assert indexed == search._score_tiered(graph, query, limit=200)


def test_idf_counts_only_labels_and_paths_even_when_other_fields_match():
    graph = fixture_graph()
    terms = ["cache", "group", "module", "metadata", "file", "zzmissing", "ca"]
    measured = search._compute_idf(graph, terms)
    for term in terms:
        count = sum(term in (node.normalized_name or node.name.lower())
                    or term in (node.source_uri or "").lower() for _, node in graph.nodes())
        assert measured[term] == math.log(1 + graph.node_count() / max(count, 1))


def test_ascii_shortcut_preserves_unicode_folding():
    assert _strip_diacritics("CacheManager_32") == "CacheManager_32"
    assert _strip_diacritics("Café e\u0301") == "Cafe e"


@pytest.mark.parametrize("fuzzy", [False, True])
def test_large_candidate_pool_top_k_matches_complete_ranking(fuzzy):
    graph = Graph()
    for index in range(1500):
        node = Node.new(NodeKind.FUNCTION, f"file::module_{index}.py::search_handler_{index % 13}")
        if index % 3:
            node.with_source(f"module_{index}.py", 1, 3)
        graph.add_node(node)
    full = search._score_tiered(graph, "search", limit=2000, fuzzy_on_candidates=fuzzy,
                                prefer_definitions=True)
    bounded = search._score_tiered(graph, "search", limit=40, fuzzy_on_candidates=fuzzy,
                                   prefer_definitions=True)
    assert bounded == full[:40]


def test_lazy_postings_invalidate_after_graph_mutation():
    graph = fixture_graph()
    assert not search._score_tiered(graph, "UniqueSentinel", fuzzy_on_candidates=False)
    node = Node.new(NodeKind.FUNCTION, "file::new.py::UniqueSentinel").with_source("new.py", 1, 2)
    nid = graph.add_node(node)
    assert search._score_tiered(graph, "UniqueSentinel", fuzzy_on_candidates=False)[0][1] == nid
    graph.rename_node(nid, "file::new.py::RenamedSentinel", "RenamedSentinel")
    assert not search._score_tiered(graph, "UniqueSentinel", fuzzy_on_candidates=False)
