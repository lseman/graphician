"""Search functions: ranked_search, search_by_name, task_aware_search, fts_ranked_search.

Uses trigram-based candidate prefilter + tiered scoring for O(candidates) instead
of O(all_nodes) complexity. The trigram index is lazy-built and cached on the
graph object, so repeated searches are fast.

See trigram_index.py for the core engine.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...core.graph import Graph
from ...core.node import NodeKind
from .content import content_search
from .fusion import _apply_noise_penalty, reciprocal_rank_fusion
from .semantic_channel import semantic_ranking
from .trigram_index import _score_tiered
from .types import SearchHit, SearchIntent
from .vocabulary import _extract_query_identifiers, _normalize_identifier, _tokenize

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
            node.normalized_qname or _normalize_identifier(node.qualified_name)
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

    # Core tiered scoring (trigram-based)
    scored = _score_tiered(
        graph, query, limit=max(limit * 3, 50), prefer_definitions=True,
        # Whole-sentence edit distance against short identifiers is both
        # expensive and uninformative; retain it for identifier lookups only.
        fuzzy_on_candidates=len(query.split()) <= 1,
    )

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
    if isinstance(intent, str):
        try:
            intent = SearchIntent(intent.lower())
        except ValueError:
            intent = None
    resolved_intent = intent or SearchIntent.classify(query)
    candidate_limit = max(limit * 3, 50) if limit > 0 else 0
    hits = task_aware_search(graph, query, limit=candidate_limit, intent=resolved_intent)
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
            semantic_hits = semantic_ranking(graph, store, query, candidate_limit)
            if semantic_hits:
                rankings.append(semantic_hits)
        hits = reciprocal_rank_fusion(rankings)
        hits.sort(key=lambda hit: (
            hit.node.qualified_name == query,
            bool(hit.node.source_uri) and hit.node.source_uri != "."
            and hit.node.kind is not NodeKind.VARIABLE,
            hit.score,
        ), reverse=True)
    descriptive = len(query.split()) > 1 and len(_extract_query_identifiers(query)) > 1
    if limit > 0 and query.strip() and (descriptive or not hits):
        by_qname = {hit.node.qualified_name: hit for hit in hits}
        body_scores: dict[str, float] = {}
        normalized_query = _normalize_identifier(query)
        for rank, (nid, score) in enumerate(content_search(graph, query, candidate_limit), 1):
            node = graph.node(nid)
            if node is None:
                continue
            # Apply the same source preferences as FTS/semantic retrieval,
            # within each coverage tier so complete matches still lead.
            tier = int(score)
            source_hit = SearchHit(id=nid, node=node, score=score - tier)
            _apply_noise_penalty(source_hit, node, normalized_query)
            body_scores[node.qualified_name] = tier + source_hit.score
            if node.qualified_name not in by_qname:
                by_qname[node.qualified_name] = SearchHit(id=nid, node=node, score=score, rank=rank)
            by_qname[node.qualified_name].reasons.append("source_match")
            by_qname[node.qualified_name].reasons.extend(source_hit.reasons)
        hits = list(by_qname.values())
        # Descriptions ask about behavior: matching body/docstring content is
        # the primary signal. Exact identifier lookups still take precedence.
        hits.sort(key=lambda hit: (
            hit.node.qualified_name == query or hit.node.name == query,
            bool(hit.node.source_uri) and hit.node.source_uri != "."
            and hit.node.kind is not NodeKind.VARIABLE,
            body_scores.get(hit.node.qualified_name, 0.0), hit.score,
        ), reverse=True)
        for hit in hits:
            hit.score = body_scores.get(hit.node.qualified_name, 0.0)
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


def token_overlap_search(
    graph: Graph,
    query: str,
    limit: int = 20,
) -> list[SearchHit]:
    """FTS-style ranked search using token overlap scoring.

    Kept for backward compatibility but uses trigram index for candidate
    prefiltering when the query is longer than 2 characters.
    """
    from .vocabulary import _extract_query_identifiers

    tokens = set(_extract_query_identifiers(query))
    if not tokens:
        return []

    hits: list[SearchHit] = []
    for nid, node in graph.nodes():
        node_tokens = set(_tokenize(node.qualified_name))
        overlap = len(tokens & node_tokens)
        total = len(tokens | node_tokens)
        if total == 0:
            continue
        score = overlap / total
        if score > 0.2:
            hits.append(SearchHit(
                id=nid,
                node=node,
                score=score,
                rank=0,
                reasons=["fts_overlap"],
            ))

    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:limit]
