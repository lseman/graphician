"""Search functions: ranked_search, search_by_name, task_aware_search, fts_ranked_search.

Uses trigram-based candidate prefilter + tiered scoring for O(candidates) instead
of O(all_nodes) complexity. The trigram index is lazy-built and cached on the
graph object, so repeated searches are fast.

See trigram_index.py for the core engine.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING, Any

from ...core.graph import Graph
from ...core.node import NodeKind
from .content import content_search
from .fusion import _merge_rankings, _noise_multiplier, reciprocal_rank_boost
from .semantic_channel import SemanticResult, semantic_retrieval
from .trigram_index import _score_tiered, task_candidate_scores
from .types import SearchHit, SearchIntent
from .vocabulary import _extract_query_identifiers, _normalize_identifier

if TYPE_CHECKING:
    from ...persistence.store import GraphStore


def ranked_search(
    graph: Graph,
    query: str,
    limit: int = 20,
) -> list[SearchHit]:
    """In-memory ranked search with trigram prefilter + tiered scoring.

    Replaces the old Levenshtein/fuzzy-based approach. Uses the graphify-inspired
    trigram index to narrow candidates, then applies tiered matching (exact >
    prefix > substring) with IDF weighting.
    """
    scored = _score_tiered(graph, query, limit=limit)

    hits: list[SearchHit] = []
    for rank, (score, nid) in enumerate(scored, start=1):
        node = graph.node(nid)
        if node is None:
            continue
        reasons: list[str] = ["name_match"]
        # Add specific reason based on match quality
        qn = _normalize_identifier(query)
        if qn and qn in (
            getattr(node, "normalized_qname", None) or _normalize_identifier(node.qualified_name)
        ):
            reasons.append("qname_match")
        if node.name.lower() == qn:
            reasons = ["exact_match"]

        hits.append(SearchHit(
            id=nid,
            node=node,
            score=score,
            rank=rank,
            reasons=reasons,
        ))

    return hits


def search_by_name(
    graph: Graph,
    name: str,
    exact: bool = False,
) -> list[SearchHit]:
    """Exact or substring name lookup.

    For exact matching, uses the fast trigram index to find candidates.
    For substring, falls through to tiered scoring which handles it natively.
    """
    limit = 50  # Allow more candidates for substring matching

    if exact:
        # Use tiered scoring -- the exact tier will dominate for exact matches
        scored = _score_tiered(
            graph, name, limit=limit, fuzzy_on_candidates=False,
        )
        hits: list[SearchHit] = []
        for rank, (_score, nid) in enumerate(scored, start=1):
            node = graph.node(nid)
            if node is None:
                continue
            if node.name.lower() == name.lower():
                hits.append(SearchHit(
                    id=nid,
                    node=node,
                    score=1.0,
                    rank=rank,
                    reasons=["exact_name_match"],
                ))
        return hits

    # Substring lookup via tiered scoring
    scored = _score_tiered(
        graph, name, limit=limit, fuzzy_on_candidates=False,
    )
    hits = []
    for rank, (score, nid) in enumerate(scored, start=1):
        node = graph.node(nid)
        if node is None:
            continue
        name_lower = name.lower()
        if name_lower in (node.name or "").lower():
            hits.append(SearchHit(
                id=nid,
                node=node,
                score=0.5 + min(score / 1000, 0.5),  # Normalize score
                rank=rank,
                reasons=["name_lookup"],
            ))
    return hits


def task_aware_search(
    graph: Graph,
    query: str,
    limit: int = 20,
    intent: SearchIntent | None = None,
) -> list[SearchHit]:
    """Intent-classified hybrid search.

    Uses trigram prefilter + tiered scoring with intent-based boosting.
    The core matching is fast (trigram candidates only), and intent boosts
    are applied post-scoring.
    """
    if limit <= 0 or not query.strip():
        return []

    if intent is None:
        intent = SearchIntent.classify(query)

    candidate_limit = max(limit * 3, 50)
    if hasattr(graph, "task_scores"):
        scored = graph.task_scores(query, candidate_limit)
    else:
        scored = task_candidate_scores(graph, query, candidate_limit)

    hits: list[SearchHit] = []
    for rank, (base_score, nid) in enumerate(scored, start=1):
        node = graph.node(nid)
        if node is None:
            continue

        score = base_score
        reasons: list[str] = ["name_match"]

        # Synthetic placeholders and local variables are useful as graph
        # plumbing but should not outrank source-backed definitions.
        if node.source_uri is None:
            score *= 0.35
        if node.kind is NodeKind.VARIABLE:
            score *= 0.5

        # Intent-based boosting
        if intent == SearchIntent.IMPACT:
            if node.kind in (NodeKind.FUNCTION, NodeKind.CLASS):
                score *= 1.3
                reasons.append("impact_boost")
        elif intent == SearchIntent.ARCHITECTURE and node.kind == NodeKind.MODULE:
            score *= 1.5
            reasons.append("architecture_boost")

        if score > 0.3:
            hits.append(SearchHit(
                id=nid,
                node=node,
                score=score,
                rank=rank,
                reasons=reasons,
            ))

    hits.sort(key=lambda h: (
        bool(h.node.source_uri) and h.node.source_uri != "."
        and h.node.kind is not NodeKind.VARIABLE,
        h.score,
    ), reverse=True)
    return hits[:limit]


# Weight of the embedding channel against source-text ranking for descriptive
# queries. Larger weights displaced correct source matches in evaluation.
_SEMANTIC_WEIGHT = 0.25
# Read embeddings deeper than the lexical channels. Otherwise a strong source
# match just past the cutoff gets no vote and falls behind weaker matches.
_SEMANTIC_DEPTH = 3


def _blend_semantic(hits: list[SearchHit], semantic_hits: list[SearchHit]) -> dict[str, float]:
    """Score ranked ``hits`` by weighted reciprocal rank with the embedding channel."""
    scores = {hit.node.qualified_name: reciprocal_rank_boost(rank, 1.0)
              for rank, hit in enumerate(hits)}
    for rank, hit in enumerate(semantic_hits):
        if hit.node.qualified_name in scores:
            scores[hit.node.qualified_name] += reciprocal_rank_boost(rank, _SEMANTIC_WEIGHT)
    return scores


@lru_cache(maxsize=4096)
def _name_terms(name: str) -> frozenset[str]:
    return frozenset(_extract_query_identifiers(_normalize_identifier(name)))


def hybrid_search(
    graph: Graph,
    query: str,
    intent: SearchIntent | str | None = None,
    limit: int = 20,
    *,
    store: GraphStore | None = None,
    use_semantic: bool = True,
) -> dict[str, Any]:
    """Compatibility search API used by the CLI, MCP, and context packs.

    The typed search functions return ``SearchHit`` objects.  This public
    boundary intentionally returns JSON-ready data because all of its callers
    expose or further compose a structured response.

    When ``store`` is given, FTS5 candidates are fused in via reciprocal-rank
    fusion, and — unless ``use_semantic`` is False — the store's durable
    embeddings contribute a dense-retrieval channel (see semantic_channel).
    A missing or unusable embedding model simply contributes no votes.
    """
    if hasattr(graph, "for_query"):
        graph = graph.for_query(query)
    if isinstance(intent, str):
        try:
            intent = SearchIntent(intent.lower())
        except ValueError:
            intent = None
    resolved_intent = intent or SearchIntent.classify(query)
    candidate_limit = max(limit * 3, 50) if limit > 0 else 0
    hits = task_aware_search(graph, query, limit=candidate_limit, intent=resolved_intent)
    descriptive = len(query.split()) > 1 and len(_extract_query_identifiers(query)) > 1
    semantic = SemanticResult(None, [])
    if store is not None and limit > 0 and query.strip():
        # Reciprocal rank fusion avoids comparing unrelated lexical scores.
        fts_hits: list[SearchHit] = []
        for rank, (qname, _score) in enumerate(store.fts_search(query, candidate_limit), 1):
            nid = graph.find_by_qname(qname)
            node = graph.node(nid) if nid is not None else None
            if node is None or nid is None:
                continue
            fts_hits.append(SearchHit(id=nid, node=node, score=0.0, rank=rank,
                                      reasons=["bm25_match"]))
        rankings: list[list[SearchHit]] = [hits, fts_hits]
        if use_semantic:
            depth = candidate_limit * _SEMANTIC_DEPTH if descriptive else candidate_limit
            semantic = semantic_retrieval(graph, store, query, depth)
            if semantic.hits:
                # Only the learned channel benefits from the extra depth.
                rankings.append(semantic.hits if semantic.learned
                                else semantic.hits[:candidate_limit])
        # These channel hits are local to this query. The later semantic
        # blend reads only their original positions and qualified names.
        merged = _merge_rankings(rankings, reuse_hits=True)
        hits = sorted(merged.values(), key=lambda hit: (
            hit.node.qualified_name != query,
            not hit.node.source_uri or hit.node.source_uri == "."
            or hit.node.kind is NodeKind.VARIABLE,
            -hit.score,
            hit.node.qualified_name,
        ))
    if limit > 0 and query.strip() and (descriptive or not hits):
        by_qname = {hit.node.qualified_name: hit for hit in hits}
        body_scores: dict[str, float] = {}
        normalized_query = _normalize_identifier(query)
        tokens = frozenset(normalized_query.split())
        query_terms = set(_extract_query_identifiers(normalized_query))
        for rank, (nid, score) in enumerate(content_search(graph, query, candidate_limit), 1):
            node = graph.node(nid)
            if node is None:
                continue
            # Apply the same source preferences as FTS/semantic retrieval,
            # within each coverage tier so complete matches still lead.
            tier = int(score)
            multiplier = _noise_multiplier(node.source_uri, tokens)
            fraction = (score - tier) * multiplier
            if descriptive and query_terms:
                coverage = len(_name_terms(node.name) & query_terms) / len(query_terms)
                fraction *= 0.9 + 0.1 * coverage
            body_scores[node.qualified_name] = tier + fraction
            hit = by_qname.get(node.qualified_name)
            if hit is None:
                hit = by_qname[node.qualified_name] = SearchHit(id=nid, node=node, score=score, rank=rank)
            hit.reasons.append("source_match")
            if multiplier < 1.0:
                hit.reasons.append("noise_penalty")
        hits = list(by_qname.values())
        # Descriptions ask about behavior: matching body/docstring content is
        # the primary signal. Exact identifier lookups still take precedence.
        def precedence(hit: SearchHit) -> tuple[bool, bool]:
            return (
                hit.node.qualified_name == query or hit.node.name == query,
                bool(hit.node.source_uri) and hit.node.source_uri != "."
                and hit.node.kind is not NodeKind.VARIABLE,
            )

        hits.sort(key=lambda hit: (
            *precedence(hit), body_scores.get(hit.node.qualified_name, 0.0), hit.score,
        ), reverse=True)
        scores = body_scores
        # Feature-hash vectors repeat lexical evidence and lowered accuracy here.
        if semantic.learned and semantic.hits:
            # Embeddings may promote a symbol across coverage tiers. Publish the
            # blended score so callers that re-sort by score keep this order.
            scores = _blend_semantic(hits, semantic.hits)
            hits.sort(key=lambda hit: (*precedence(hit), scores[hit.node.qualified_name]),
                      reverse=True)
        for hit in hits:
            hit.score = scores.get(hit.node.qualified_name, 0.0)
    if not hits and query.strip() and limit > 0:
        # Identifier abbreviations such as "hlpr" retain subsequence lookup.
        needle = query.strip().lower()
        for nid, node in graph.nodes():
            characters = iter(node.qualified_name.lower())
            if all(character in characters for character in needle):
                hits.append(SearchHit(id=nid, node=node, score=0.4,
                                      reasons=["subsequence_match"]))
        hits.sort(key=lambda hit: (
            not bool(hit.node.source_uri), len(hit.node.qualified_name), hit.node.qualified_name,
        ))
    hits = hits[:max(0, limit)]
    return {
        "query": query,
        "intent": resolved_intent.value,
        "results": [
            {
                "id": hit.id.value,
                "qualified_name": hit.node.qualified_name,
                "name": hit.node.name,
                "kind": hit.node.kind.value,
                "source_uri": hit.node.source_uri,
                "line_start": hit.node.line_start,
                "line_end": hit.node.line_end,
                "score": round(hit.score, 6),
                "reasons": hit.reasons,
            }
            for hit in hits
        ],
    }
