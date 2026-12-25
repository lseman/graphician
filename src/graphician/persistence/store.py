"""SQLite persistence for the Graphician code graph.

A single database holds nodes, edges, file hashes, embeddings and metadata.
``GraphStore`` combines the parts, each of which lives in its own module:

- ``connection``: schema, connection lifecycle and metadata
- ``graph_reader`` and ``graph_writer``: loading and saving the current graph
- ``file_state``: source hashes, saved extraction results, update marker
- ``embedding_store`` and ``text_search``: similarity and full-text search
- ``history``: snapshots and earlier versions of nodes and edges
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from .connection import IncompatibleDatabaseError
from .embedding_store import DEFAULT_EMBEDDING_DIM
from .embeddings.local import DEFAULT_EMBEDDING_MODEL, encode_embedding
from .file_state import FileStateStore
from .graph_writer import GraphWriter
from .history import HistoryStore
from .records import EdgeIdentity, edge_identity, parse_confidence
from .text_search import TextSearchStore

__all__ = [
    "DEFAULT_EMBEDDING_DIM",
    "DEFAULT_EMBEDDING_MODEL",
    "EdgeIdentity",
    "GraphStore",
    "IncompatibleDatabaseError",
    "edge_identity",
    "parse_confidence",
]

# Smaller savings do not justify rewriting the file after an update.
_SPARSE_BYTES = 16 * 1024 * 1024


class GraphStore(GraphWriter, HistoryStore, FileStateStore, TextSearchStore):
    """SQLite-backed graph persistence.

    Schema:
    - nodes: id, kind, name, qualified_name, source_uri, line_start,
      line_end, properties, source_text, valid_from, valid_to
    - edges: id, kind, confidence, properties, valid_from, valid_to,
      src_id, dst_id
    - file_state: path, hash, indexed_at_unix
    - meta: key, value
    """

    @classmethod
    def open_in_memory(cls) -> GraphStore:
        """Open an in-memory SQLite database for testing.

        Mirrors the Rust ``open_in_memory``.
        """
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        store = GraphStore.__new__(GraphStore)
        store._conn = conn
        store._closed = False
        store.db_path = Path(":memory:")
        store._init_schema()
        return store

    def status(self) -> dict[str, Any]:
        """Get database status information."""
        node_count = self._conn.execute("SELECT COUNT(*) as cnt FROM nodes").fetchone()["cnt"]
        edge_count = self._conn.execute("SELECT COUNT(*) as cnt FROM edges").fetchone()["cnt"]
        kind_dist = self._conn.execute(
            "SELECT kind, COUNT(*) as cnt FROM nodes GROUP BY kind"
        ).fetchall()
        edge_dist = self._conn.execute(
            "SELECT kind, COUNT(*) as cnt FROM edges GROUP BY kind"
        ).fetchall()
        last_updated = self.get_metadata("last_updated")

        return {
            "node_count": node_count,
            "edge_count": edge_count,
            "kind_distribution": {r["kind"]: r["cnt"] for r in kind_dist},
            "edge_distribution": {r["kind"]: r["cnt"] for r in edge_dist},
            "last_updated": last_updated,
            "snapshots": len(self.list_snapshots()),
        }

    def compact(self, *, only_if_sparse: bool = False) -> int:
        """Return unused pages to the filesystem and report the bytes reclaimed.

        SQLite keeps deleted pages for reuse, so an index stays large after its
        project shrinks. This also rewrites older float64 vectors as float32.
        With ``only_if_sparse``, do nothing unless enough space is unused to
        justify rewriting the file.
        """
        def pages(name: str) -> int:
            return int(self._conn.execute(f"PRAGMA {name}").fetchone()[0])

        before, page_size = pages("page_count"), pages("page_size")
        unused = pages("freelist_count")
        if only_if_sparse and (unused * page_size < _SPARSE_BYTES or unused * 4 < before):
            return 0
        from .embeddings.local import decode_embedding

        with self._conn:
            legacy = self._conn.execute(
                "SELECT node_id, model, vector FROM embeddings "
                "WHERE length(vector) > 0 AND length(vector) % 8 = 0"
            ).fetchall()
            self._conn.executemany(
                "UPDATE embeddings SET vector = ? WHERE node_id = ? AND model = ?",
                ((encode_embedding(decode_embedding(row["vector"]) or []),
                  row["node_id"], row["model"]) for row in legacy),
            )
        if legacy:
            self._invalidate_embeddings_cache()
        self._conn.execute("VACUUM")
        # In WAL mode the main file shrinks only once the log is checkpointed.
        self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
        return max(0, before - pages("page_count")) * page_size
