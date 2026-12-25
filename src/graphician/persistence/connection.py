"""Open the database, create its schema, and hold what every store part shares."""

from __future__ import annotations

import contextlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Self

from ..core.edge import Edge, EdgeKind
from ..core.node import Node, NodeKind
from .records import parse_confidence
from .utils import edge_properties

UPDATE_MARKER = "update_marker"


class IncompatibleDatabaseError(RuntimeError):
    """Raised when a database does not use Ariadne's canonical schema."""


class StoreConnection:
    """Connection lifecycle, metadata and row decoding."""

    def __init__(self, db_path: str | Path, read_only: bool = False) -> None:
        self.db_path = Path(db_path)
        is_uri = str(db_path).startswith("file:")
        self._conn = sqlite3.connect(str(self.db_path), uri=is_uri)
        self._closed = False
        self._conn.row_factory = sqlite3.Row
        try:
            self._validate_existing_schema()
            self._validate_embeddings_schema()
        except Exception:
            self._conn.close()
            self._closed = True
            raise
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()
        from .search_schema import _SCHEMA
        self._conn.executescript(_SCHEMA)

    def _validate_existing_schema(self) -> None:
        """Accept only the canonical Rust Ariadne database layout."""
        has_nodes = self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='nodes'"
        ).fetchone()
        if has_nodes is None:
            return
        columns = {
            row["name"] for row in self._conn.execute("PRAGMA table_info('nodes')")
        }
        required = {"id", "kind", "name", "qualified_name", "properties"}
        if not required.issubset(columns):
            raise IncompatibleDatabaseError(
                f"{self.db_path} does not use the canonical Rust Ariadne schema"
            )

    def _validate_embeddings_schema(self) -> None:
        """Reject retired embedding layouts without changing user data."""
        columns = self._conn.execute("PRAGMA table_info('embeddings')").fetchall()
        if columns:
            primary = [row["name"] for row in sorted(columns, key=lambda row: row["pk"]) if row["pk"]]
            if primary != ["node_id", "model"]:
                raise IncompatibleDatabaseError(f"{self.db_path} requires a fresh index with the current embeddings schema")

    def _init_schema(self) -> None:
        """Create the canonical Rust-compatible schema."""
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS nodes (
                id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL,
                qualified_name TEXT NOT NULL UNIQUE, source_uri TEXT,
                line_start INTEGER, line_end INTEGER,
                properties TEXT NOT NULL DEFAULT '{}', valid_from TEXT,
                valid_to TEXT, source_text TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_nodes_kind ON nodes(kind);
            CREATE INDEX IF NOT EXISTS idx_nodes_qname ON nodes(qualified_name);
            CREATE INDEX IF NOT EXISTS idx_nodes_source ON nodes(source_uri);
            CREATE INDEX IF NOT EXISTS idx_nodes_valid ON nodes(valid_from, valid_to);

            CREATE TABLE IF NOT EXISTS edges (
                id INTEGER PRIMARY KEY,
                src_id INTEGER NOT NULL REFERENCES nodes(id),
                dst_id INTEGER NOT NULL REFERENCES nodes(id),
                kind TEXT NOT NULL, confidence REAL NOT NULL,
                conf_class TEXT NOT NULL,
                properties TEXT NOT NULL DEFAULT '{}',
                valid_from TEXT, valid_to TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src_id);
            CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst_id);
            CREATE INDEX IF NOT EXISTS idx_edges_kind ON edges(kind);
            CREATE INDEX IF NOT EXISTS idx_edges_valid ON edges(valid_from, valid_to);

            CREATE TABLE IF NOT EXISTS file_fragments (
                path TEXT PRIMARY KEY,
                key TEXT NOT NULL,
                hash TEXT NOT NULL,
                payload BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS file_interfaces (
                path TEXT PRIMARY KEY,
                key TEXT NOT NULL,
                hash TEXT NOT NULL,
                payload BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS embeddings (
                node_id INTEGER NOT NULL REFERENCES nodes(id),
                model TEXT NOT NULL, vector BLOB NOT NULL,
                PRIMARY KEY (node_id, model)
            );
            CREATE INDEX IF NOT EXISTS idx_embeddings_model ON embeddings(model);
            CREATE TABLE IF NOT EXISTS node_versions (
                id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL,
                qualified_name TEXT NOT NULL, source_uri TEXT,
                line_start INTEGER, line_end INTEGER,
                properties TEXT NOT NULL DEFAULT '{}', valid_from TEXT,
                valid_to TEXT, source_text TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_node_versions_qname ON node_versions(qualified_name);
            CREATE INDEX IF NOT EXISTS idx_node_versions_source ON node_versions(source_uri);
            CREATE INDEX IF NOT EXISTS idx_node_versions_valid ON node_versions(valid_from, valid_to);
            CREATE TABLE IF NOT EXISTS edge_versions (
                id INTEGER PRIMARY KEY, src_qname TEXT NOT NULL,
                dst_qname TEXT NOT NULL, kind TEXT NOT NULL,
                confidence REAL NOT NULL, conf_class TEXT NOT NULL,
                properties TEXT NOT NULL DEFAULT '{}', source_uri TEXT,
                valid_from TEXT, valid_to TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_edge_versions_src ON edge_versions(src_qname);
            CREATE INDEX IF NOT EXISTS idx_edge_versions_dst ON edge_versions(dst_qname);
            CREATE INDEX IF NOT EXISTS idx_edge_versions_kind ON edge_versions(kind);
            CREATE INDEX IF NOT EXISTS idx_edge_versions_valid ON edge_versions(valid_from, valid_to);

            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS file_state (
                path TEXT PRIMARY KEY, hash TEXT NOT NULL,
                indexed_at_unix INTEGER NOT NULL
            );
            INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', '2');

            CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
                kind, name, qualified_name,
                tokenize = "unicode61 separators '_' remove_diacritics 1"
            );

            CREATE TABLE IF NOT EXISTS graph_snapshots (
                snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                payload TEXT NOT NULL
            );
        """)

    def get_metadata(self, key: str) -> str | None:
        """Get a metadata value."""
        row = self._conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def _set_metadata(self, key: str, value: str) -> None:
        """Set a metadata value."""
        self._conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
            (key, value),
        )

    def set_metadata(self, key: str, value: str) -> None:
        """Persist repository or adapter metadata."""
        with self._conn:
            self._set_metadata(key, value)

    def _clear_update_marker(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM meta WHERE key = ?", (UPDATE_MARKER,))

    def _invalidate_embeddings_cache(self) -> None:
        cache = getattr(self, "_embedding_matrix_cache", None)
        if cache is not None:
            cache.clear()

    def _resolve_qname(self, qname: str) -> int | None:
        """Resolve a qualified name to its database ID."""
        row = self._conn.execute(
            "SELECT id FROM nodes WHERE qualified_name = ?", (qname,)
        ).fetchone()
        return row["id"] if row else None

    def _row_to_node(self, row: sqlite3.Row) -> Node:
        """Convert a database row to a Node."""
        return Node(
            kind=NodeKind(row["kind"]),
            name=row["name"],
            qualified_name=row["qualified_name"],
            source_uri=row["source_uri"],
            line_start=row["line_start"],
            line_end=row["line_end"],
            properties=json.loads(row["properties"]) if row["properties"] else {},
            source_text=row["source_text"],
            valid_from=row["valid_from"],
            valid_to=row["valid_to"],
        )

    def _edge_row_to_edge(self, row: sqlite3.Row) -> Edge:
        """Convert a database row to an Edge."""
        conf_class = row["conf_class"] if row["conf_class"] else "extracted"
        confidence = parse_confidence(conf_class, row["confidence"])
        return Edge(
            kind=EdgeKind(row["kind"]),
            confidence=confidence,
            properties=edge_properties(row["properties"], confidence, row["confidence"]),
            valid_from=row["valid_from"],
            valid_to=row["valid_to"],
        )

    @property
    def conn(self) -> sqlite3.Connection:
        """Raw SQLite connection for temporal and differential queries.

        Mirrors the Rust ``conn`` accessor.
        """
        return self._conn

    def close(self) -> None:
        """Close the database connection."""
        if not getattr(self, "_closed", True):
            self._conn.close()
            self._closed = True

    def __del__(self) -> None:
        """Best-effort safety net for abandoned stores.

        Callers should still use ``with GraphStore(...)`` or ``close()``;
        this prevents SQLite connections from leaking when ownership is lost.
        """
        with contextlib.suppress(Exception):
            self.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
