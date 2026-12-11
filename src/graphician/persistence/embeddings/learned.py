"""Query/document encoding for locally installed learned embedding models.

Learned models (for example ``all-MiniLM-L6-v2`` via sentence-transformers)
are an optional dependency. This module isolates the lazy import and caches
loaded encoders process-wide, so a long-lived session (MCP server, watch
mode) pays the torch load cost once per model instead of once per query.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Process-level cache: model name -> loaded SentenceTransformer.
_ENCODERS: dict[str, Any] = {}


def get_encoder(model_name: str) -> Any:
    """Load and cache the SentenceTransformer for ``model_name``.

    Raises whatever sentence-transformers raises when the model cannot be
    loaded (ImportError when the dependency is missing, hub/download errors
    otherwise). Callers that treat learned embeddings as best-effort should
    catch broadly and degrade to another retrieval channel.
    """
    if model_name not in _ENCODERS:
        from sentence_transformers import SentenceTransformer

        _ENCODERS[model_name] = SentenceTransformer(model_name)
    return _ENCODERS[model_name]


def encode_texts(model_name: str, texts: list[str]) -> list[list[float]] | None:
    """Encode ``texts`` with a learned model, or return None if unavailable.

    Vectors are L2-normalized so that a dot product equals cosine similarity,
    matching the convention used when these embeddings were built.
    """
    try:
        encoder = get_encoder(model_name)
    except Exception as exc:  # noqa: BLE001 -- best-effort: ImportError, missing model cache, hub failure
        logger.debug("learned embedding model %r unavailable: %s", model_name, exc)
        return None
    vectors = encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return [[float(value) for value in vector] for vector in vectors]
