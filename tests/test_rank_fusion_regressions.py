"""Ranking invariants across retrievers, score scales, and insertion orders."""

from __future__ import annotations

from unittest.mock import Mock

import pytest

from graphician.analysis.search import hybrid_search
from graphician.analysis.search.fusion import (
    apply_source_saturation,
    boost_multi_hit_sources,
    fts_ranked_search,
    reciprocal_rank_fusion,
)
from graphician.analysis.search.types import SearchHit
from graphician.core import Graph, Node, NodeKind


def make_hits():
    graph = Graph()
    hits = []
    for name, source, score in (
        ("alpha", "shared.py", 1.0),
        ("beta", "shared.py", 10.0),
        ("gamma", "other.py", 5.0),
    ):
        node = Node.new(NodeKind.FUNCTION, f"app::{name}").with_source(source, 1, 3)
        nid = graph.add_node(node)
        hits.append(SearchHit(id=nid, node=graph.node(nid), score=score, reasons=["name"]))
    return graph, hits


def test_fusion_rewards_agreement_and_ignores_raw_score_scales():
    _, (alpha, beta, gamma) = make_hits()
    # Alpha has a tiny raw score but agreement from both retrievers.
    beta.score = 1e20
    gamma.score = -1e20
    fused = reciprocal_rank_fusion([[beta, alpha], [gamma, alpha]])
    assert fused[0].id == alpha.id
    assert fused[0].score == pytest.approx(2 / 62)
    assert beta.score == 1e20
    fused[0].reasons.append("new_reason")
    assert alpha.reasons == ["name"]


def test_duplicate_candidates_cannot_vote_or_displace_other_symbols():
    _, (alpha, beta, _) = make_hits()
    unique = reciprocal_rank_fusion([[alpha, beta], [beta]])
    duplicates = reciprocal_rank_fusion([[alpha, alpha, beta], [beta, beta]])
    assert duplicates == unique
    assert len(duplicates) == 2


def test_equal_scores_have_stable_order_across_retriever_order():
    _, (alpha, beta, _) = make_hits()
    assert reciprocal_rank_fusion([[alpha], [beta]]) == reciprocal_rank_fusion([[beta], [alpha]])


def test_diversity_preserves_strongest_hit_regardless_of_insertion_order():
    scores = []
    for reverse in (False, True):
        graph, hits = make_hits()
        if reverse:
            hits.reverse()
        merged = {hit.id.value: hit for hit in hits}
        boost_multi_hit_sources(merged, graph)
        apply_source_saturation(merged, graph)
        by_name = {hit.node.name: hit.score for hit in merged.values()}
        assert by_name["beta"] > 10.0
        assert by_name["alpha"] == pytest.approx(0.72)
        scores.append(by_name)
    assert scores[0] == scores[1]


def test_fts_semantic_api_is_invariant_to_retriever_score_scales(monkeypatch):
    graph, (alpha, beta, gamma) = make_hits()
    monkeypatch.setattr("graphician.analysis.search.search.ranked_search",
                        lambda *args: [beta, alpha])
    results = []
    for scale in (1.0, 1e20):
        beta.score = scale
        results.append(fts_ranked_search(
            graph, "unrelated", fts_hits=[("missing", 0), (alpha.node.qualified_name, scale)],
            semantic_hits=[(alpha.node.qualified_name, -scale), (gamma.node.qualified_name, 0)],
        ))
    assert results[0] == results[1]
    assert results[0][0].id == alpha.id
    assert {"name", "fts5", "semantic"} <= set(results[0][0].reasons)


@pytest.mark.parametrize("limit,query", [(0, "alpha"), (-1, "alpha"), (20, " ")])
def test_empty_or_nonpositive_search_does_no_retrieval(monkeypatch, limit, query):
    retrieve = Mock(side_effect=AssertionError("retrieval should be skipped"))
    monkeypatch.setattr("graphician.analysis.search.search.ranked_search", retrieve)
    assert fts_ranked_search(Graph(), query, limit=limit) == []


def test_public_search_ignores_duplicate_and_stale_fts_candidates():
    graph, (alpha, beta, _) = make_hits()
    store = Mock()
    store.fts_search.return_value = [(beta.node.qualified_name, 100),
                                     (alpha.node.qualified_name, 1)]
    expected = hybrid_search(graph, "alpha", store=store)
    store.fts_search.return_value = [("missing", 0), (beta.node.qualified_name, 100),
                                     (beta.node.qualified_name, 100),
                                     (alpha.node.qualified_name, 1)]
    assert hybrid_search(graph, "alpha", store=store) == expected


def test_hybrid_ranking_reuses_hits_without_leaking_scores_or_reasons(monkeypatch):
    graph, (alpha, beta, _) = make_hits()
    alpha.node.source_uri = "benchmarks/shared.py"
    store = Mock()
    store.fts_search.return_value = [(alpha.node.qualified_name, 1.0)]
    monkeypatch.setattr("graphician.analysis.search.search.content_search",
                        lambda *_: [(alpha.id, 1.5), (beta.id, 1.5)])

    def results(query):
        return {row["name"]: row for row in hybrid_search(
            graph, query, store=store, use_semantic=False,
        )["results"]}

    first = results("alpha beta")
    assert first["alpha"]["score"] < first["beta"]["score"]
    assert first["alpha"]["reasons"].count("noise_penalty") == 1
    assert "bm25_match" in first["alpha"]["reasons"]
    for query in ("alpha beta benchmarking", "alpha beta examples"):
        explicit = results(query)
        assert explicit["alpha"]["score"] == explicit["beta"]["score"]
        assert "noise_penalty" not in explicit["alpha"]["reasons"]
    assert results("alpha beta") == first


def test_public_fusion_owns_its_reasons_and_deduplicates_first_vote():
    _, (alpha, _, _) = make_hits()
    alpha.reasons = ["name", "name"]
    result = reciprocal_rank_fusion([[alpha]])
    assert result[0].reasons == ["name"]
    assert result[0] is not alpha
    assert alpha.reasons == ["name", "name"]
