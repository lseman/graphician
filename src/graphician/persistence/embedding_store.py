"""Store node embeddings and search them by similarity."""

from __future__ import annotations

import logging
import math
import sqlite3
from typing import Any

from .connection import StoreConnection
from .embeddings.local import (
    DEFAULT_EMBEDDING_MODEL,
    embedding_source_text,
    encode_embedding,
    semantic_embedding,
)

logger = logging.getLogger(__name__)

DEFAULT_EMBEDDING_DIM: int = 384

# Semantic-search scoring: cosine threshold for a stored vector to be a
# candidate, and the row-chunk size for the numpy fast path (bounds memory).
_EMBEDDING_SCORE_THRESHOLD: float = 0.20
_EMBEDDING_SCORE_CHUNK: int = 4096


class EmbeddingStore(StoreConnection):
    """Durable vectors for the built-in, learned and external models."""

    def save_embeddings(self, model: str, vectors: dict[str, list[float]]) -> None:
        """Save embeddings keyed by qualified name.

        The vectors are stored as BLOBs (struct-packed floats).
        """
        if not model.strip():
            raise ValueError("embedding model must not be empty")
        from ..persistence.embeddings.local import encode_embedding

        with self._conn:
            self._conn.execute("DELETE FROM embeddings WHERE model = ?", (model,))
            self._conn.executemany(
                "INSERT INTO embeddings(node_id, model, vector) VALUES (?, ?, ?)",
                [
                    (self._resolve_qname(qname), model, encode_embedding(vector))
                    for qname, vector in vectors.items()
                    if self._resolve_qname(qname) is not None
                ],
            )
        self._invalidate_embeddings_cache()

    def load_embeddings(self, model: str) -> dict[str, list[float]]:
        """Load embeddings for a given model, keyed by qualified name."""
        from ..persistence.embeddings.local import decode_embedding

        rows = self._conn.execute(
            "SELECT node_id, vector FROM embeddings WHERE model = ?", (model,)
        ).fetchall()

        # Map node_id back to qualified_name
        node_map: dict[int, str] = {}
        for node_id, qname in self._conn.execute(
            "SELECT id, qualified_name FROM nodes"
        ).fetchall():
            node_map[node_id] = qname

        result: dict[str, list[float]] = {}
        for row in rows:
            nid = row["node_id"]
            qname = node_map.get(nid)
            if qname is not None:
                vec = decode_embedding(row["vector"])
                if vec is not None:
                    result[qname] = vec
        return result

    def clear_embeddings(self, model: str | None = None) -> None:
        with self._conn:
            if model is None:
                self._conn.execute("DELETE FROM embeddings")
            else:
                self._conn.execute("DELETE FROM embeddings WHERE model = ?", (model,))
        self._invalidate_embeddings_cache()

    def get_embedding_stats(self) -> tuple[int, str | None] | None:
        """Return (count, model) or None if no embeddings.

        With several models stored, reports the default hash model when it
        is present; otherwise the single stored model; otherwise the total
        count with ``None`` as an ambiguous model label.
        """
        rows = self._conn.execute(
            "SELECT model, COUNT(*) AS cnt FROM embeddings GROUP BY model ORDER BY model"
        ).fetchall()
        if not rows:
            return None
        for row in rows:
            if row["model"] == DEFAULT_EMBEDDING_MODEL:
                return (row["cnt"], row["model"])
        if len(rows) == 1:
            return (rows[0]["cnt"], rows[0]["model"])
        return (sum(row["cnt"] for row in rows), None)

    def embedding_model_names(self) -> list[str]:
        """Skip duplicate index entries when only model names are needed."""
        # Each MIN seeks the next distinct key in idx_embeddings_model.
        # One statement also keeps the entire enumeration on one snapshot.
        rows = self._conn.execute("""
            WITH RECURSIVE names(model) AS (
                SELECT MIN(model) FROM embeddings
                UNION ALL
                SELECT (SELECT MIN(model) FROM embeddings WHERE model > names.model)
                FROM names WHERE model IS NOT NULL
            )
            SELECT model FROM names WHERE model IS NOT NULL ORDER BY model
        """)
        return [row[0] for row in rows]

    def embedding_models(self) -> list[tuple[str, int]]:
        """Return ``(model, row_count)`` for every model stored in embeddings.

        Ordered by model name. More than one model can coexist (for example a
        learned index beside the built-in hash index); callers that search must
        pick a model whose encoder produced both the query and the vectors.
        """
        rows = self._conn.execute(
            "SELECT model, COUNT(*) AS cnt FROM embeddings GROUP BY model ORDER BY model"
        ).fetchall()
        return [(str(row["model"]), int(row["cnt"])) for row in rows]

    def refresh_embeddings(self, node_ids: set[int]) -> None:
        """Regenerate local embeddings dropped for changed nodes."""
        if not node_ids:
            return
        stored_models = {name for name, _count in self.embedding_models()}
        if DEFAULT_EMBEDDING_MODEL in stored_models:
            self._rebuild_local_embeddings_for_ids(node_ids)

    def _rebuild_local_embeddings_for_ids(self, node_ids: set[int]) -> None:
        """Regenerate local embeddings for the selected persisted nodes."""
        if not node_ids:
            return
        placeholders = ",".join("?" for _ in node_ids)
        rows = self._conn.execute(
            f"""SELECT id, kind, name, qualified_name, source_uri, source_text
                FROM nodes
                WHERE id IN ({placeholders})
                  AND qualified_name NOT LIKE 'call::%'""",
            tuple(sorted(node_ids)),
        ).fetchall()
        with self._conn:
            self._conn.executemany(
                "INSERT OR REPLACE INTO embeddings (node_id, model, vector) VALUES (?, ?, ?)",
                [
                    (
                        row["id"],
                        DEFAULT_EMBEDDING_MODEL,
                        encode_embedding(
                            semantic_embedding(
                                embedding_source_text(
                                    row["kind"],
                                    row["name"],
                                    row["qualified_name"],
                                    row["source_uri"],
                                    row["source_text"],
                                )
                            )
                        ),
                    )
                    for row in rows
                ],
            )

    def rebuild_embeddings(self) -> int:
        """Rebuild all embeddings from node data using the local model.

        Deletes the hash model's existing embeddings, then regenerates them
        for every non-placeholder node. Embeddings from other models
        (learned or external) are left untouched. Returns the number of
        embeddings stored.

        Mirrors the Rust ``rebuild_embeddings``.
        """
        from ..persistence.embeddings.local import (
            embedding_source_text,
            encode_embedding,
            semantic_embedding,
        )

        nodes_data = self._fetch_embeddable_nodes()

        with self._conn:
            self._conn.execute(
                "DELETE FROM embeddings WHERE model = ?", (DEFAULT_EMBEDDING_MODEL,)
            )
            self._conn.executemany(
                "INSERT INTO embeddings (node_id, model, vector) VALUES (?, ?, ?)",
                [
                    (
                        row["id"],
                        DEFAULT_EMBEDDING_MODEL,
                        encode_embedding(
                            semantic_embedding(
                                embedding_source_text(
                                    row["kind"],
                                    row["name"],
                                    row["qualified_name"],
                                    row["source_uri"],
                                    row["source_text"],
                                )
                            )
                        ),
                    )
                    for row in nodes_data
                ],
            )

        self._invalidate_embeddings_cache()
        stats = self.get_embedding_stats()
        return stats[0] if stats else 0

    def rebuild_external_embeddings(
        self,
        config: dict[str, Any] | None = None,
    ) -> int:
        """Rebuild embeddings using an external provider (OpenAI / Google / Ollama).

        Args:
            config: Dict with keys ``provider`` (one of ``openai-embedding``,
                ``google-embedding``, ``ollama-embedding``) and optionally
                ``api_key`` and ``dimension``. If ``None`` falls back to the
                ``build_external_embeddings`` helper from the embeddings module.

        Returns the number of embeddings stored.

        Mirrors the Rust ``rebuild_external_embeddings``.
        """
        from ..persistence.embeddings import (
            ExternalEmbeddingConfig,
            external_embedding_from_config,
        )

        if config is None:
            config = {}

        ext_config = ExternalEmbeddingConfig(**config)
        model_name = ext_config.model or (
            {
                "openai-embedding": "text-embedding-3-small",
                "google-embedding": "text-embedding-004",
                "ollama-embedding": "nomic-embed-text",
            }.get(ext_config.provider, "unknown")
        )
        storage_model = f"{ext_config.provider}:{model_name}"

        # Build vectors before opening the write transaction.
        nodes_data = self._fetch_embeddable_nodes()
        vectors: dict[str, list[float]] = {}
        for row in nodes_data:
            text = embedding_source_text(
                row["kind"],
                row["name"],
                row["qualified_name"],
                row["source_uri"],
                row["source_text"],
            )
            try:
                vec = external_embedding_from_config(ext_config, text)
            except Exception as e:  # noqa: BLE001 -- external embedding API raises varied errors
                logger.warning("failed to embed %s: %s", row["qualified_name"], e)
                continue
            if len(vec) != ext_config.dimension:
                logger.warning(
                    "dimension mismatch for %s: expected %d, got %d",
                    row["qualified_name"],
                    ext_config.dimension,
                    len(vec),
                )
                continue
            vectors[row["qualified_name"]] = vec

        # save_embeddings replaces only this model's rows; other models'
        # embeddings (hash, learned) survive an external rebuild.
        with self._conn:
            self.save_embeddings(storage_model, vectors)

        return len(vectors)

    def _fetch_embeddable_nodes(self) -> list[sqlite3.Row]:
        """Fetch node data for embedding generation.

        Returns rows with columns: id, kind, name, qualified_name,
        source_uri, source_text. Mirrors the Rust ``fetch_embeddable_nodes``.
        """
        return self._conn.execute(
            "SELECT id, kind, name, qualified_name, source_uri, source_text "
            "FROM nodes WHERE qualified_name NOT LIKE 'call::%'"
        ).fetchall()

    def _embedding_cache(self) -> dict[str, tuple[list[str], Any, Any]]:
        """Per-process decoded embedding matrices keyed by model name.

        Lazy so both construction paths (``__init__`` and ``open_in_memory``)
        share one code path; writes to the embeddings table invalidate it via
        :meth:`_invalidate_embeddings_cache`.
        """
        cache = getattr(self, "_embedding_matrix_cache", None)
        if cache is None:
            cache = {}
            self._embedding_matrix_cache = cache
        return cache

    def semantic_search(
        self,
        query: str,
        limit: int = 20,
        *,
        query_vector: list[float] | None = None,
        model: str | None = None,
    ) -> list[tuple[str, float]]:
        """Search one embedding space with a matching query encoder.

        The built-in hash model can encode queries locally. Learned/external
        indexes require a query_vector generated by that model; this method
        never downloads a model or sends an implicit network request.
        """
        if not query or not query.strip() or limit <= 0:
            return []

        if model is None:
            models = self.embedding_model_names()
            if not models:
                return []
            if len(models) != 1:
                raise ValueError("multiple embedding models stored; specify model")
            model = models[0]
        if query_vector is None:
            if model != DEFAULT_EMBEDDING_MODEL:
                raise ValueError(f"model {model!r} requires a query_vector from the same encoder")
            query_vector = semantic_embedding(query)
        if not query_vector or not all(math.isfinite(value) for value in query_vector):
            raise ValueError("query_vector must contain finite values and must not be empty")

        import numpy as np

        dimension = len(query_vector)
        query_norm = float(np.linalg.norm(np.asarray(query_vector, dtype=np.float64)))
        if query_norm == 0.0:
            return []

        from .embeddings import matrix_cache
        from .embeddings.local import embedding_layout

        key = matrix_cache.snapshot_key(self._conn, model)
        cache = self._embedding_cache()
        # SQLite data_version tracks commits from other connections and
        # total_changes covers local direct SQL, including subsequently rolled-back writes.
        stamp = (self._conn.total_changes, self._conn.execute("PRAGMA data_version").fetchone()[0],
                 key[:3] if key else None)
        if stamp != getattr(self, "_embedding_stamp", None):
            cache.clear()
            self._embedding_stamp = stamp
        entry = None if self._conn.in_transaction else cache.get(model)
        if entry is None and key is not None:
            entry = matrix_cache.lookup(key)
        if entry is None:
            rows = self._conn.execute(
                "SELECT n.qualified_name, e.vector FROM embeddings e "
                "JOIN nodes n ON e.node_id = n.id "
                "WHERE e.model = ? AND n.qualified_name NOT LIKE 'call::%' "
                "ORDER BY n.qualified_name",
                (model,),
            )
            # Empty or malformed blobs are skipped; wrong dimensions are an error.
            cached_names: list[str] = []
            blocks: list[Any] = []
            for qname, blob in rows:
                layout = embedding_layout(blob) if blob else None
                if layout is None or layout[1] == 0:
                    continue
                if layout[1] != dimension:
                    rows.close()
                    raise ValueError("query_vector dimension does not match stored model")
                cached_names.append(qname)
                blocks.append(np.frombuffer(blob, dtype=layout[0], count=dimension)
                              .astype(np.float32, copy=False))
            rows.close()
            if blocks:
                matrix = np.stack(blocks)
                norms = np.linalg.norm(matrix, axis=1)
            else:
                matrix = np.empty((0, dimension), dtype=np.float32)
                norms = np.empty(0, dtype=np.float32)
            entry = (cached_names, matrix, norms)
            # A writer may have committed between reading the key and scanning
            # the vectors. Only publish if both reads saw the same generation.
            if key is not None and key == matrix_cache.snapshot_key(self._conn, model):
                matrix_cache.publish(key, entry)
        if not self._conn.in_transaction and entry[0]:
            cache[model] = entry
        cached_names, matrix, norms = entry
        if matrix.shape[1] != dimension:
            raise ValueError("query_vector dimension does not match stored model")

        # Normalize first so an unusually large query cannot overflow float32.
        query_unit = (np.asarray(query_vector, dtype=np.float64) / query_norm).astype(np.float32)

        from .._extract import SemanticTopK

        # Keep float32 cosine arithmetic unchanged. Pass the contiguous score
        # buffer directly to Rust and materialize only the winning Python rows.
        top = SemanticTopK(min(limit, len(cached_names)), _EMBEDDING_SCORE_THRESHOLD)
        for start in range(0, len(cached_names), _EMBEDDING_SCORE_CHUNK):
            stop = start + _EMBEDDING_SCORE_CHUNK
            with np.errstate(divide="ignore", invalid="ignore"):
                scores = (matrix[start:stop] @ query_unit) / norms[start:stop]
            top.push(scores)
        return [(cached_names[index], score) for index, score in top.finish()]
