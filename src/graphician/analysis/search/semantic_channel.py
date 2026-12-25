"""Persistent-embedding retrieval channel for hybrid_search.

Bridges GraphStore's durable ``embeddings`` table into the in-memory search
pipeline: encode the query with a model that matches the stored vectors, ask
the store for nearest neighbours, and return SearchHit objects ready for
reciprocal-rank fusion alongside the lexical channels.

Model policy: an explicit ``model`` wins. Otherwise every stored model is a
candidate — learned models first (they carry semantic quality the hash model
cannot), the zero-dependency hash model last as the always-available floor.
The first candidate that can encode the query in this process serves the
channel; if none can, the channel contributes nothing and lexical search
stands alone. Production search therefore works on a bare install (hash
embeddings only) and upgrades automatically when learned embeddings are
present.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import TYPE_CHECKING, NamedTuple

from ...core.graph import Graph
from ...persistence.embeddings.local import DEFAULT_EMBEDDING_MODEL, semantic_embedding
from .types import SearchHit

if TYPE_CHECKING:
    from ...persistence.store import GraphStore

logger = logging.getLogger(__name__)


class SemanticResult(NamedTuple):
    """Ranked hits and the model that served them, if any."""

    model: str | None
    hits: list[SearchHit]

    @property
    def learned(self) -> bool:
        """Whether a trained encoder, rather than feature hashing, ranked the hits."""
        return self.model is not None and self.model != DEFAULT_EMBEDDING_MODEL


@lru_cache(maxsize=512)
def _encode_query_cached(model: str, query: str) -> tuple[float, ...] | None:
    """Cached :func:`encode_query` body — repeated queries in MCP/watch loops
    skip re-encoding (and the learned model's batch call entirely)."""
    if model == DEFAULT_EMBEDDING_MODEL:
        return tuple(semantic_embedding(query))
    from ...persistence.embeddings.learned import encode_texts

    vectors = encode_texts(model, [query])
    return tuple(vectors[0]) if vectors else None


def encode_query(model: str, query: str) -> list[float] | None:
    """Encode ``query`` with the same model that built the stored vectors.

    Results are memoized per ``(model, query)``. Returns ``None`` when this
    process cannot encode with ``model`` (a learned model whose
    sentence-transformers dependency or model cache is missing), so callers
    can fall back to another stored model.
    """
    vector = _encode_query_cached(model, query)
    return list(vector) if vector is not None else None


def semantic_ranking(
    graph: Graph,
    store: GraphStore,
    query: str,
    limit: int,
    model: str | None = None,
) -> list[SearchHit]:
    """Nearest-neighbour hits from the store's durable embeddings."""
    return semantic_retrieval(graph, store, query, limit, model).hits


def semantic_retrieval(
    graph: Graph,
    store: GraphStore,
    query: str,
    limit: int,
    model: str | None = None,
) -> SemanticResult:
    """Nearest-neighbour hits, with the stored model that ranked them.

    Hits are empty when nothing is stored, the query is empty, or no candidate
    model can encode the query here — callers fuse whatever comes back, so a
    missing channel never breaks lexical search.
    """
    if limit <= 0 or not query.strip():
        return SemanticResult(None, [])
    try:
        return _semantic_hits(graph, store, query, limit, model)
    except Exception:
        # Best-effort channel: a store that cannot serve embeddings must
        # never take lexical search down with it.
        logger.warning("semantic channel failed; continuing without it", exc_info=True)
        return SemanticResult(None, [])


def _semantic_hits(
    graph: Graph,
    store: GraphStore,
    query: str,
    limit: int,
    model: str | None,
) -> SemanticResult:
    stored_models = store.embedding_models()
    if not stored_models:
        return SemanticResult(None, [])
    if model is not None:
        candidates = [model]
    else:
        names = [name for name, _count in stored_models]
        # Learned models first; the hash model sorts last and always works.
        candidates = sorted(names, key=lambda name: (name == DEFAULT_EMBEDDING_MODEL, name))
    for candidate in candidates:
        query_vector = encode_query(candidate, query)
        if query_vector is None:
            continue
        try:
            rows = store.semantic_search(
                query, limit=limit, query_vector=query_vector, model=candidate
            )
        except ValueError as exc:
            logger.debug("semantic channel: skipping model %r (%s)", candidate, exc)
            continue
        hits: list[SearchHit] = []
        for rank, (qname, score) in enumerate(rows, 1):
            nid = graph.find_by_qname(qname)
            node = graph.node(nid) if nid is not None else None
            if node is None or nid is None:
                continue
            hits.append(SearchHit(id=nid, node=node, score=score, rank=rank,
                                  reasons=["semantic_match"]))
        return SemanticResult(candidate, hits)
    logger.debug("semantic channel: no stored model could encode the query")
    return SemanticResult(None, [])
