"""SQLite persistence for the Graphician code graph.

Stores nodes, edges, file hashes, and metadata in a single SQLite database.
Supports incremental updates via file hash comparison.
Includes schema migrations, versioned tables for temporal tracking,
and confidence class tracking.
"""

from __future__ import annotations

import contextlib
import heapq
import json
import logging
import math
import sqlite3
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .._extract import (
    load_graph_sqlite,
    save_graph_incremental_sqlite,
    save_graph_sqlite,
)
from ..core.edge import Confidence, Edge, EdgeKind
from ..core.gc_pause import gc_paused
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import Node, NodeKind
from .embeddings.local import (
    DEFAULT_EMBEDDING_MODEL,
    embedding_source_text,
    encode_embedding,
    semantic_embedding,
)
from .sqlite_runtime import native_sqlite_compatible
from .utils import (
    confidence_class_name,
    edge_properties,
    graph_from_payload,
    graph_to_payload,
    now_iso,
    now_unix,
)

logger = logging.getLogger(__name__)

# Property text that marks results of explicit enrichment commands (jedi,
# spring-di, and rust-analyzer or other compiler evidence).
_ENRICHMENTS = ("jedi_enrichment", "spring_di", "compiler_evidence")
_UPDATE_MARKER = "update_marker"

DEFAULT_EMBEDDING_DIM: int = 384

# Semantic-search scoring: cosine threshold for a stored vector to be a
# candidate, and the row-chunk size for the numpy fast path (bounds memory).
_EMBEDDING_SCORE_THRESHOLD: float = 0.20
_EMBEDDING_SCORE_CHUNK: int = 4096


class IncompatibleDatabaseError(RuntimeError):
    """Raised when a database does not use Ariadne's canonical schema."""


@dataclass(frozen=True)
class EdgeIdentity:
    """Unique identity string for an edge (src_qname, dst_qname, kind)."""
    src_qname: str
    dst_qname: str
    kind: EdgeKind

    def to_string(self) -> str:
        return f"{self.src_qname}\x1f{self.dst_qname}\x1f{self.kind.value}"


def edge_identity(src_qname: str, dst_qname: str, kind: EdgeKind) -> EdgeIdentity:
    """Create a unique edge identity string (src_qname, dst_qname, kind)."""
    return EdgeIdentity(src_qname, dst_qname, kind)


def parse_confidence(conf_class: str, confidence: float) -> Confidence:
    """Parse confidence class from DB string to Confidence enum."""
    if conf_class == "extracted":
        return Confidence.EXTRACTED
    elif conf_class == "ambiguous":
        return Confidence.AMBIGUOUS
    else:
        return Confidence.INFERRED


class GraphStore:
    """SQLite-backed graph persistence.

    Schema:
    - nodes: id, kind, name, qualified_name, source_uri, line_start,
      line_end, properties, source_text, valid_from, valid_to
    - edges: id, kind, confidence, properties, valid_from, valid_to,
      src_id, dst_id
    - file_state: path, hash, indexed_at_unix
    - meta: key, value
    """

    def __init__(self, db_path: str | Path, read_only: bool = False) -> None:
        self.db_path = Path(db_path)
        is_uri = str(db_path).startswith("file:")
        self._conn = sqlite3.connect(str(self.db_path), uri=is_uri)
        self._closed = False
        self._conn.row_factory = sqlite3.Row
        try:
            reset = self._reset_legacy_python_schema()
            self._validate_existing_schema()
        except Exception:
            self._conn.close()
            self._closed = True
            raise
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()
        self._migrate_embeddings_composite_key()
        if reset:
            self._set_metadata("requires_rebuild", "1")
            self._conn.commit()

    def _reset_legacy_python_schema(self) -> bool:
        """Destructively replace the retired Python-only database layout."""
        has_nodes = self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='nodes'"
        ).fetchone()
        if has_nodes is None:
            return False
        columns = {
            row["name"] for row in self._conn.execute("PRAGMA table_info('nodes')")
        }
        if "node_id" not in columns:
            return False
        self._conn.executescript("""
            DROP TABLE IF EXISTS nodes_fts;
            DROP TABLE IF EXISTS embeddings;
            DROP TABLE IF EXISTS edges;
            DROP TABLE IF EXISTS nodes;
            DROP TABLE IF EXISTS edge_versions;
            DROP TABLE IF EXISTS node_versions;
            DROP TABLE IF EXISTS file_state;
            DROP TABLE IF EXISTS metadata;
            DROP TABLE IF EXISTS meta;
            DROP TABLE IF EXISTS graph_snapshots;
            DROP TABLE IF EXISTS file_fragments;
        """)
        return True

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

    def _migrate_embeddings_composite_key(self) -> None:
        """Widen a legacy embeddings table to one row per (node, model).

        The original layout keyed ``embeddings`` by ``node_id`` alone, so a
        learned model could never coexist with the hash model on the same
        node. Detects that shape and rebuilds the table in place; existing
        rows are preserved unchanged. Idempotent: databases already using
        the composite key return immediately.
        """
        info = self._conn.execute("PRAGMA table_info('embeddings')").fetchall()
        if not info:
            return
        key_columns = sorted(row["name"] for row in info if row["pk"])
        if key_columns == ["model", "node_id"]:
            return
        logger.info("Migrating embeddings table to composite (node_id, model) key")
        self._conn.executescript("""
            BEGIN;
            CREATE TABLE embeddings_composite (
                node_id INTEGER NOT NULL REFERENCES nodes(id),
                model TEXT NOT NULL, vector BLOB NOT NULL,
                PRIMARY KEY (node_id, model)
            );
            INSERT OR IGNORE INTO embeddings_composite (node_id, model, vector)
                SELECT e.node_id, e.model, e.vector
                FROM embeddings e JOIN nodes n ON n.id = e.node_id;
            DROP TABLE embeddings;
            ALTER TABLE embeddings_composite RENAME TO embeddings;
            CREATE INDEX IF NOT EXISTS idx_embeddings_model ON embeddings(model);
            COMMIT;
        """)

    # ── Save graph ───────────────────────────────────────────────────

    @gc_paused()
    def save_graph(self, graph: Graph, file_hashes: dict[str, str] | None = None) -> None:
        """Save a complete graph to the database.

        Clears existing data and re-inserts everything.
        """
        logger.info("Saving graph with %d nodes, %d edges", graph.node_count(), graph.edge_count())
        self._clear_update_marker()

        if self._native_sqlite_available(save_graph_sqlite) and not self._has_embeddings():
            try:
                self._save_graph_native(graph, file_hashes)
                return
            except Exception:
                logger.warning("Native graph save failed; using Python fallback", exc_info=True)

        with self._conn:
            # Clear existing data. A full save re-inserts every node with
            # fresh ids, so embedding rows are snapshotted by qualified name
            # into a temp table and re-keyed onto the new nodes after
            # insertion: learned indexes survive rebuilds for symbols that
            # still exist, and vectors of removed symbols are dropped. The
            # snapshot also clears embeddings before nodes, satisfying the
            # embeddings -> nodes foreign key (a full save over an embedded
            # database used to fail with FOREIGN KEY constraint failed).
            self._conn.execute("DROP TABLE IF EXISTS _preserved_embeddings")
            self._conn.execute(
                """CREATE TEMP TABLE _preserved_embeddings AS
                   SELECT e.model, n.qualified_name AS qname, e.vector
                   FROM embeddings e JOIN nodes n ON n.id = e.node_id"""
            )
            self._conn.execute("DELETE FROM edges")
            self._conn.execute("DELETE FROM embeddings")
            self._conn.execute("DELETE FROM nodes")
            self._invalidate_embeddings_cache()

            # A full save starts from empty tables, so batch insertion avoids
            # two SQLite statements per node (INSERT followed by UPDATE).
            self._conn.executemany(
                """INSERT INTO nodes
                   (kind, name, qualified_name, source_uri, line_start, line_end,
                    properties, source_text, valid_from, valid_to)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        node.kind.value,
                        node.name,
                        node.qualified_name,
                        node.source_uri,
                        node.line_start,
                        node.line_end,
                        json.dumps(node.properties),
                        node.source_text,
                        node.valid_from,
                        node.valid_to,
                    )
                    for _, node in graph.nodes()
                ],
            )
            qname_to_db_id = {
                str(row["qualified_name"]): int(row["id"])
                for row in self._conn.execute(
                    "SELECT id, qualified_name FROM nodes"
                ).fetchall()
            }

            # Insert edges using qname mapping
            edge_rows = []
            for _eid, src, dst, edge in graph.edges():
                src_node = graph.node(src)
                dst_node = graph.node(dst)
                if src_node and dst_node:
                    src_db = qname_to_db_id.get(src_node.qualified_name)
                    dst_db = qname_to_db_id.get(dst_node.qualified_name)
                    if src_db is not None and dst_db is not None:
                        conf_class = (
                            edge.confidence.class_name()
                            if hasattr(edge.confidence, "class_name")
                            else confidence_class_name(edge.confidence)
                        )
                        conf_score = edge.score()
                        edge_rows.append(
                            (
                                edge.kind.value,
                                conf_score,
                                conf_class,
                                json.dumps(edge.properties),
                                edge.valid_from,
                                edge.valid_to,
                                src_db,
                                dst_db,
                            )
                        )
            self._conn.executemany(
                """INSERT INTO edges
                   (kind, confidence, conf_class, properties, valid_from,
                    valid_to, src_id, dst_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                edge_rows,
            )

            # Re-key preserved embeddings onto the fresh node ids. Symbols
            # that no longer exist find no match and their vectors drop; a
            # duplicate qname keeps the first row (PK is node_id+model).
            self._conn.execute(
                """INSERT OR IGNORE INTO embeddings (node_id, model, vector)
                   SELECT n.id, p.model, p.vector
                   FROM _preserved_embeddings p
                   JOIN nodes n ON n.qualified_name = p.qname"""
            )
            self._conn.execute("DROP TABLE _preserved_embeddings")

            # Sync FTS5 index from nodes table
            self._conn.execute("DELETE FROM nodes_fts")
            self._conn.execute(
                "INSERT INTO nodes_fts (rowid, kind, name, qualified_name) "
                "SELECT id, kind, name, qualified_name FROM nodes"
            )

            # Update file hashes
            if file_hashes is not None:
                self._conn.execute("DELETE FROM file_state")
                now_unix_ts = int(now_unix())
                self._conn.executemany(
                    """INSERT OR REPLACE INTO file_state
                       (path, hash, indexed_at_unix) VALUES (?, ?, ?)""",
                    [(path, hash_val, now_unix_ts) for path, hash_val in file_hashes.items()],
                )

            # Update metadata
            self._set_metadata("node_count", str(graph.node_count()))
            self._set_metadata("edge_count", str(graph.edge_count()))
            self._set_metadata("last_updated", now_iso())

    def _native_sqlite_available(self, operation: Any) -> bool:
        """Return whether a separate native connection can address this store."""
        path = str(self.db_path)
        if (operation is None or path == ":memory:" or path.startswith("file:")
                or self._conn.in_transaction or not native_sqlite_compatible()):
            return False
        # Publish committed Python WAL frames before opening a separate native
        # connection. Fall back when active readers prevent synchronization.
        try:
            checkpoint = self._conn.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
        except sqlite3.OperationalError:
            return False
        return checkpoint is not None and checkpoint[0] == 0 and checkpoint[1] == checkpoint[2]

    def _save_graph_native(
        self,
        graph: Graph,
        file_hashes: dict[str, str] | None,
    ) -> None:
        """Serialize the graph once and execute the canonical SQLite transaction in Rust."""
        if save_graph_sqlite is None:
            raise RuntimeError("native graph persistence is unavailable")
        node_rows, edge_rows = self._native_graph_rows(graph)
        ts_iso = now_iso()
        save_graph_sqlite(
            str(self.db_path),
            node_rows,
            edge_rows,
            list(file_hashes.items()) if file_hashes is not None else None,
            ts_iso,
            int(now_unix()),
        )
        # Refresh Python's page cache after the separate native writer commits.
        self._conn.execute("PRAGMA shrink_memory")

    def _native_graph_rows(self, graph: Graph) -> tuple[list[Any], list[Any]]:
        """Normalize Python graph objects for native persistence operations."""
        node_rows = [
            (
                node_id.value,
                node.kind.value,
                node.name,
                node.qualified_name,
                node.source_uri,
                node.line_start,
                node.line_end,
                json.dumps(node.properties),
                node.source_text,
                node.valid_from,
                node.valid_to,
            )
            for node_id, node in graph.nodes()
        ]
        edge_rows = []
        for _edge_id, source, target, edge in graph.edges():
            if graph.node(source) is None or graph.node(target) is None:
                continue
            edge_rows.append(
                (
                    source.value,
                    target.value,
                    edge.kind.value,
                    edge.score(),
                    confidence_class_name(edge.confidence),
                    json.dumps(edge.properties) if edge.properties else "{}",
                    edge.valid_from,
                    edge.valid_to,
                )
            )
        return node_rows, edge_rows

    def _has_embeddings(self) -> bool:
        row = self._conn.execute("SELECT 1 FROM embeddings LIMIT 1").fetchone()
        return row is not None

    @gc_paused()
    def save_graph_incremental(
        self,
        graph: Graph,
        file_hashes: dict[str, str] | None = None,
    ) -> None:
        """Synchronize the active graph while preserving unchanged rows.

        Stable node and edge IDs are retained, FTS rows are refreshed only
        for changed nodes, and hash-model embeddings are regenerated only for
        the affected nodes. Embeddings from learned or external models are
        invalidated for changed nodes because rebuilding them may require a
        model load or network access; re-run ``graphician embed`` to restore
        them.
        """
        self._clear_update_marker()
        if (
            self._native_sqlite_available(save_graph_incremental_sqlite)
            and not self._has_embeddings()
        ):
            try:
                self._save_graph_incremental_native(graph, file_hashes)
                return
            except Exception:
                logger.warning(
                    "Native incremental graph save failed; using Python fallback",
                    exc_info=True,
                )

        # Capture hash-model presence BEFORE invalidation deletes rows: when
        # every row of a model is invalidated, reading the embeddings table
        # afterwards would wrongly conclude the model never existed.
        had_hash_embeddings = self._conn.execute(
            "SELECT 1 FROM embeddings WHERE model = ? LIMIT 1", (DEFAULT_EMBEDDING_MODEL,)
        ).fetchone() is not None

        existing_nodes = {
            row["qualified_name"]: row
            for row in self._conn.execute("SELECT * FROM nodes").fetchall()
        }
        target_qnames = {node.qualified_name for _, node in graph.nodes()}
        removed_node_ids = {
            int(row["id"])
            for qname, row in existing_nodes.items()
            if qname not in target_qnames
        }
        changed_node_ids: set[int] = set()
        qname_to_db_id: dict[str, int] = {}

        with self._conn:
            for _, node in graph.nodes():
                properties = json.dumps(node.properties)
                values = (
                    node.kind.value,
                    node.name,
                    node.source_uri,
                    node.line_start,
                    node.line_end,
                    properties,
                    node.source_text,
                    node.valid_from,
                    node.valid_to,
                )
                existing = existing_nodes.get(node.qualified_name)
                if existing is None:
                    cursor = self._conn.execute(
                        """INSERT INTO nodes
                           (kind, name, qualified_name, source_uri, line_start, line_end,
                            properties, source_text, valid_from, valid_to)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            node.kind.value,
                            node.name,
                            node.qualified_name,
                            node.source_uri,
                            node.line_start,
                            node.line_end,
                            properties,
                            node.source_text,
                            node.valid_from,
                            node.valid_to,
                        ),
                    )
                    assert cursor.lastrowid is not None
                    db_id = cursor.lastrowid
                    changed_node_ids.add(db_id)
                else:
                    db_id = int(existing["id"])
                    stored = (
                        existing["kind"],
                        existing["name"],
                        existing["source_uri"],
                        existing["line_start"],
                        existing["line_end"],
                        existing["properties"],
                        existing["source_text"],
                        existing["valid_from"],
                        existing["valid_to"],
                    )
                    if stored != values:
                        self._conn.execute(
                            """UPDATE nodes SET
                               kind=?, name=?, source_uri=?, line_start=?, line_end=?,
                               properties=?, source_text=?, valid_from=?, valid_to=?
                               WHERE id=?""",
                            (*values, db_id),
                        )
                        changed_node_ids.add(db_id)
                qname_to_db_id[node.qualified_name] = db_id

            existing_edges: dict[tuple[Any, ...], list[int]] = {}
            for row in self._conn.execute("SELECT * FROM edges").fetchall():
                key = (
                    int(row["src_id"]),
                    int(row["dst_id"]),
                    row["kind"],
                    float(row["confidence"]),
                    row["conf_class"],
                    row["properties"],
                    row["valid_from"],
                    row["valid_to"],
                )
                existing_edges.setdefault(key, []).append(int(row["id"]))

            for _, src, dst, edge in graph.edges():
                src_node = graph.node(src)
                dst_node = graph.node(dst)
                if src_node is None or dst_node is None:
                    continue
                confidence = edge.score()
                conf_class = confidence_class_name(edge.confidence)
                properties = json.dumps(edge.properties)
                key = (
                    qname_to_db_id[src_node.qualified_name],
                    qname_to_db_id[dst_node.qualified_name],
                    edge.kind.value,
                    confidence,
                    conf_class,
                    properties,
                    edge.valid_from,
                    edge.valid_to,
                )
                retained = existing_edges.get(key)
                if retained:
                    retained.pop()
                    continue
                self._insert_edge(
                    edge,
                    qname_to_db_id[src_node.qualified_name],
                    qname_to_db_id[dst_node.qualified_name],
                )

            stale_edge_ids = [
                edge_id for ids in existing_edges.values() for edge_id in ids
            ]
            if stale_edge_ids:
                self._conn.executemany(
                    "DELETE FROM edges WHERE id=?",
                    [(edge_id,) for edge_id in stale_edge_ids],
                )

            invalidated_ids = changed_node_ids | removed_node_ids
            if invalidated_ids:
                self._conn.executemany(
                    "DELETE FROM nodes_fts WHERE rowid=?",
                    [(node_id,) for node_id in invalidated_ids],
                )
                self._conn.executemany(
                    "DELETE FROM embeddings WHERE node_id=?",
                    [(node_id,) for node_id in invalidated_ids],
                )
                self._invalidate_embeddings_cache()

            if removed_node_ids:
                self._conn.executemany(
                    "DELETE FROM nodes WHERE id=?",
                    [(node_id,) for node_id in removed_node_ids],
                )

            if changed_node_ids:
                placeholders = ",".join("?" for _ in changed_node_ids)
                self._conn.execute(
                    f"""INSERT INTO nodes_fts
                        (rowid, kind, name, qualified_name)
                        SELECT id, kind, name, qualified_name
                        FROM nodes WHERE id IN ({placeholders})""",
                    tuple(sorted(changed_node_ids)),
                )

            if file_hashes is not None:
                self._conn.execute("DELETE FROM file_state")
                now_unix_ts = int(now_unix())
                self._conn.executemany(
                    "INSERT INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
                    [(path, value, now_unix_ts) for path, value in file_hashes.items()],
                )

            self._set_metadata("node_count", str(graph.node_count()))
            self._set_metadata("edge_count", str(graph.edge_count()))
            self._set_metadata("last_updated", now_iso())

        if changed_node_ids and had_hash_embeddings:
            # Rebuild the hash model's rows for changed nodes; presence was
            # captured before invalidation deleted rows. Learned-model rows
            # for changed nodes stay invalidated (see docstring); re-run
            # ``graphician embed`` to restore them.
            self._rebuild_local_embeddings_for_ids(changed_node_ids)

    def _save_graph_incremental_native(
        self,
        graph: Graph,
        file_hashes: dict[str, str] | None,
    ) -> None:
        """Apply a stable-ID graph delta through the native SQLite adapter."""
        if save_graph_incremental_sqlite is None:
            raise RuntimeError("native incremental persistence is unavailable")
        node_rows, edge_rows = self._native_graph_rows(graph)
        save_graph_incremental_sqlite(
            str(self.db_path),
            node_rows,
            edge_rows,
            list(file_hashes.items()) if file_hashes is not None else None,
            now_iso(),
            int(now_unix()),
        )
        self._conn.execute("PRAGMA shrink_memory")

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

    def _insert_node(self, node: Node) -> int:
        """Insert a node and return its database ID."""
        cursor = self._conn.execute(
            """INSERT OR IGNORE INTO nodes
               (kind, name, qualified_name, source_uri, line_start, line_end,
                properties, source_text, valid_from, valid_to)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                node.kind.value,
                node.name,
                node.qualified_name,
                node.source_uri,
                node.line_start,
                node.line_end,
                json.dumps(node.properties),
                node.source_text,
                node.valid_from,
                node.valid_to,
            ),
        )
        node_id = cursor.lastrowid
        if node_id is None:
            # Node already exists (same qualified_name)
            row = self._conn.execute(
                "SELECT id FROM nodes WHERE qualified_name = ?",
                (node.qualified_name,),
            ).fetchone()
            node_id = row["id"] if row else 0

        # Update the node
        self._conn.execute(
            """UPDATE nodes SET
               kind=?, name=?, source_uri=?, line_start=?, line_end=?,
               properties=?, source_text=?, valid_from=?, valid_to=?
               WHERE id=?""",
            (
                node.kind.value,
                node.name,
                node.source_uri,
                node.line_start,
                node.line_end,
                json.dumps(node.properties),
                node.source_text,
                node.valid_from,
                node.valid_to,
                node_id,
            ),
        )

        return node_id

    def _insert_edge(
        self,
        edge: Edge,
        src_db_id: int,
        dst_db_id: int,
    ) -> None:
        """Insert an edge."""
        conf_class = edge.confidence.class_name() if hasattr(edge.confidence, 'class_name') else confidence_class_name(edge.confidence)
        conf_score = edge.score()
        self._conn.execute(
            """INSERT INTO edges
               (kind, confidence, conf_class, properties, valid_from, valid_to, src_id, dst_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                edge.kind.value,
                conf_score,
                conf_class,
                json.dumps(edge.properties),
                edge.valid_from,
                edge.valid_to,
                src_db_id,
                dst_db_id,
            ),
        )

    # ── Load graph ───────────────────────────────────────────────────

    @gc_paused()
    def load_search_graph(self) -> Graph:
        """Load every node, in canonical order, for edge-independent search.

        Source bodies, properties and node IDs match ``load_graph``. This view
        deliberately has no edges and must not be used for graph traversal.
        """
        return self._load_nodes()[0]

    def _load_nodes(self) -> tuple[Graph, dict[int, NodeId]]:
        graph = Graph()
        database_to_id: dict[int, NodeId] = {}
        for row in self._conn.execute("SELECT * FROM nodes ORDER BY id"):
            database_to_id[int(row["id"])] = graph.add_node(self._row_to_node(row))
        return graph, database_to_id

    @gc_paused()
    def load_graph(self) -> Graph:
        """Load a graph from the database."""
        if self._native_sqlite_available(load_graph_sqlite):
            try:
                return self._load_graph_native()
            except Exception:
                logger.warning("Native graph load failed; using Python fallback", exc_info=True)

        graph, database_to_id = self._load_nodes()

        # Load edges using qname mapping
        edge_rows = self._conn.execute("SELECT * FROM edges ORDER BY id").fetchall()
        for row in edge_rows:
            edge = self._edge_row_to_edge(row)
            src_id = database_to_id.get(int(row["src_id"]))
            dst_id = database_to_id.get(int(row["dst_id"]))
            if src_id is not None and dst_id is not None:
                graph.add_edge(src_id, dst_id, edge)

        logger.info("Loaded graph: %d nodes, %d edges", graph.node_count(), graph.edge_count())
        return graph

    def _load_graph_native(self) -> Graph:
        """Load canonical SQLite rows in Rust and restore the Python graph interface."""
        if load_graph_sqlite is None:
            raise RuntimeError("native graph persistence is unavailable")
        node_rows, edge_rows = load_graph_sqlite(str(self.db_path))
        graph = Graph()
        database_to_id: dict[int, NodeId] = {}
        for (
            database_id,
            kind,
            name,
            qualified_name,
            source_uri,
            line_start,
            line_end,
            properties,
            source_text,
            valid_from,
            valid_to,
        ) in node_rows:
            node_id = graph.add_node(
                Node(
                    kind=NodeKind(kind),
                    name=name,
                    qualified_name=qualified_name,
                    source_uri=source_uri,
                    line_start=line_start,
                    line_end=line_end,
                    properties=json.loads(properties) if properties else {},
                    source_text=source_text,
                    valid_from=valid_from,
                    valid_to=valid_to,
                )
            )
            database_to_id[database_id] = node_id
        for (
            source_database_id,
            target_database_id,
            kind,
            confidence,
            confidence_class,
            properties,
            valid_from,
            valid_to,
        ) in edge_rows:
            source = database_to_id.get(source_database_id)
            target = database_to_id.get(target_database_id)
            if source is None or target is None:
                continue
            graph.add_edge(
                source,
                target,
                Edge(
                    kind=EdgeKind(kind),
                    confidence=parse_confidence(confidence_class, confidence),
                    properties=edge_properties(properties, confidence_class, confidence),
                    valid_from=valid_from,
                    valid_to=valid_to,
                ),
            )
        logger.info("Loaded graph: %d nodes, %d edges", graph.node_count(), graph.edge_count())
        return graph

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

    # ── File hashes / file_state ─────────────────────────────────────

    def get_file_hashes(self) -> dict[str, str]:
        """Get all stored file hashes (legacy alias)."""
        rows = self._conn.execute("SELECT path, hash FROM file_state").fetchall()
        return {row["path"]: row["hash"] for row in rows}

    def get_file_state(self) -> dict[str, dict[str, Any]]:
        """Get all file state entries with timestamps."""
        rows = self._conn.execute("SELECT path, hash, indexed_at_unix FROM file_state").fetchall()
        return {
            row["path"]: {
                "hash": row["hash"],
                "indexed_at": row["indexed_at_unix"],
            }
            for row in rows
        }

    def set_file_hash(self, path: str, hash_val: str) -> None:
        """Store a file hash for incremental update detection."""
        now_unix_ts = int(now_unix())
        self._conn.execute(
            "INSERT OR REPLACE INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
            (path, hash_val, now_unix_ts),
        )

    def set_file_hashes(self, hashes: dict[str, str]) -> None:
        """Bulk store file hashes."""
        now_unix_ts = int(now_unix())
        self._conn.execute("DELETE FROM file_state")
        self._conn.executemany(
            "INSERT OR REPLACE INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
            [(p, h, now_unix_ts) for p, h in hashes.items()],
        )

    def get_changed_files(self, current_hashes: dict[str, str]) -> tuple[list[str], list[str]]:
        """Compare current file hashes with stored hashes.

        Returns (changed_files, deleted_files).
        """
        stored = self.get_file_hashes()
        changed = [p for p, h in current_hashes.items() if stored.get(p) != h]
        deleted = [p for p in stored if p not in current_hashes]
        return changed, deleted

    # ── Metadata ─────────────────────────────────────────────────────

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

    # ── Saved extraction fragments ──────────────────────────────────

    def load_fragments(self, key: str) -> dict[str, tuple[str, bytes]]:
        """Return saved fragments produced under ``key``, by file path."""
        rows = self._conn.execute(
            "SELECT path, hash, payload FROM file_fragments WHERE key = ?", (key,)
        ).fetchall()
        return {row["path"]: (row["hash"], row["payload"]) for row in rows}

    def save_fragments(
        self, key: str, added: dict[str, tuple[str, bytes]], current_paths: set[str],
    ) -> None:
        """Add new fragments and drop those of other keys or vanished files."""
        with self._conn:
            self._conn.execute("DELETE FROM file_fragments WHERE key != ?", (key,))
            stored = {row[0] for row in self._conn.execute("SELECT path FROM file_fragments")}
            self._conn.executemany(
                "DELETE FROM file_fragments WHERE path = ?",
                [(path,) for path in stored - current_paths],
            )
            self._conn.execute("DELETE FROM file_interfaces WHERE key != ?", (key,))
            self._conn.executemany(
                "DELETE FROM file_interfaces WHERE path = ?",
                [(path,) for path in stored - current_paths],
            )
            self._conn.executemany(
                "INSERT OR REPLACE INTO file_fragments(path, key, hash, payload) VALUES (?, ?, ?, ?)",
                [(path, key, digest, payload) for path, (digest, payload) in added.items()],
            )

    def fragment_hashes(self, key: str) -> dict[str, str]:
        """Content hashes of the fragments saved under ``key``, by file path."""
        rows = self._conn.execute("SELECT path, hash FROM file_fragments WHERE key = ?", (key,))
        return {row["path"]: row["hash"] for row in rows}

    def load_fragment(self, path: str) -> bytes:
        row = self._conn.execute(
            "SELECT payload FROM file_fragments WHERE path = ?", (path,)
        ).fetchone()
        return row["payload"]

    def load_interfaces(self, key: str) -> dict[str, tuple[str, bytes]]:
        """Return saved interface fragments produced under ``key``, by file path."""
        rows = self._conn.execute(
            "SELECT path, hash, payload FROM file_interfaces WHERE key = ?", (key,)
        ).fetchall()
        return {row["path"]: (row["hash"], row["payload"]) for row in rows}

    # ── Updating in place ───────────────────────────────────────────

    def _row_extent(self) -> list[int]:
        return [
            value or 0
            for table in ("nodes", "edges", "file_fragments")
            for value in self._conn.execute(f"SELECT COUNT(*), MAX(rowid) FROM {table}").fetchone()
        ]

    def set_update_marker(self, inputs: str) -> None:
        """Record that the stored graph is what extraction made from ``inputs``."""
        self.set_metadata(_UPDATE_MARKER, json.dumps([inputs, self._row_extent()]))

    def matches_update_marker(self, inputs: str) -> bool:
        """Whether nothing has rewritten the graph since it was marked."""
        stored = self.get_metadata(_UPDATE_MARKER)
        return stored is not None and json.loads(stored) == [inputs, self._row_extent()]

    def _clear_update_marker(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM meta WHERE key = ?", (_UPDATE_MARKER,))

    def has_enrichments_from(self, paths: list[str]) -> bool:
        """Whether enrichment edges start in any of ``paths``."""
        marked = " OR ".join("e.properties LIKE ?" for _ in _ENRICHMENTS)
        files = ",".join("?" for _ in paths)
        return self._conn.execute(
            f"""SELECT 1 FROM nodes s JOIN edges e ON e.src_id = s.id
                WHERE s.source_uri IN ({files}) AND ({marked}) LIMIT 1""",
            [*paths, *(f'%"{name}"%' for name in _ENRICHMENTS)],
        ).fetchone() is not None

    def refresh_embeddings(self, node_ids: set[int]) -> None:
        """Regenerate local embeddings dropped for changed nodes."""
        if not node_ids:
            return
        stored_models = {name for name, _count in self.embedding_models()}
        if DEFAULT_EMBEDDING_MODEL in stored_models:
            self._rebuild_local_embeddings_for_ids(node_ids)

    # ── Carried across updates ──────────────────────────────────────

    @gc_paused()
    def carry_forward(self, graph: Graph, unchanged_paths: set[str]) -> None:
        """Copy onto a rebuilt graph what extraction alone cannot recreate.

        Rows that already existed keep the revision that introduced them, and
        enrichment edges survive while their source file is unchanged.
        """
        # Enrichments first: revisions are matched on the final edge properties.
        self._carry_enrichments(graph, unchanged_paths)
        self._carry_revisions(graph)

    def _carry_revisions(self, graph: Graph) -> None:
        stored_ids: dict[str, int] = {}
        introduced: dict[str, str] = {}
        for db_id, name, valid_from in self._conn.execute(
            "SELECT id, qualified_name, valid_from FROM nodes"
        ):
            stored_ids[name] = db_id
            if valid_from is not None:
                introduced[name] = valid_from
        ids: dict[int, int] = {}
        for node_id, node in graph.nodes():
            db_id = stored_ids.get(node.qualified_name)
            if db_id is not None:
                ids[node_id.value] = db_id
            if node.valid_from is None:
                node.valid_from = introduced.get(node.qualified_name)

        since = {
            (src, dst, kind, properties): valid_from
            for src, dst, kind, properties, valid_from in self._conn.execute(
                "SELECT src_id, dst_id, kind, properties, valid_from FROM edges "
                "WHERE valid_from IS NOT NULL"
            )
        }
        if not since:
            return
        for _, source, target, edge in graph.edges():
            if edge.valid_from is None:
                # Properties are compared as the save encodes them.
                encoded = json.dumps(edge.properties) if edge.properties else "{}"
                edge.valid_from = since.get(
                    (ids.get(source.value), ids.get(target.value), edge.kind.value, encoded)
                )

    def _carry_enrichments(self, graph: Graph, unchanged_paths: set[str]) -> None:
        marked = " OR ".join("e.properties LIKE ?" for _ in _ENRICHMENTS)
        rows = self._conn.execute(
            f"""SELECT s.qualified_name, s.source_uri, d.qualified_name, e.kind,
                       e.confidence, e.conf_class, e.properties, e.valid_from
                FROM edges e JOIN nodes s ON s.id = e.src_id JOIN nodes d ON d.id = e.dst_id
                WHERE {marked}""",
            [f'%"{name}"%' for name in _ENRICHMENTS],
        ).fetchall()
        for src, uri, dst, kind, score, conf_class, properties, valid_from in rows:
            source, target = graph.find_by_qname(src), graph.find_by_qname(dst)
            if source is None or target is None or uri not in unchanged_paths:
                continue
            confidence = parse_confidence(conf_class, score)
            restored = edge_properties(properties, confidence, score)
            matching = [edge for node, edge in graph.out_neighbors(source)
                        if node == target and edge.kind.value == kind]
            if not matching:
                graph.add_edge(source, target, Edge(
                    EdgeKind(kind), confidence, restored, valid_from=valid_from,
                ))
            elif "compiler_evidence" in restored:
                # Compiler evidence also upgrades edges that extraction finds.
                for edge in matching:
                    edge.confidence = confidence
                    edge.properties.update(restored)

    # ── Immutable snapshots ─────────────────────────────────────────

    @gc_paused()
    def create_snapshot(self, label: str, graph: Graph | None = None) -> None:
        """Persist the current active graph under a stable label.

        Without ``graph``, the stored rows are copied directly, which avoids
        building a graph in memory. The payload is stored as compressed JSON.
        """
        if not label.strip():
            raise ValueError("snapshot label must not be empty")
        content = self._stored_payload() if graph is None else graph_to_payload(graph)
        encoded = json.dumps(content, separators=(",", ":")).encode()
        payload = zlib.compress(encoded, level=1)
        with self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO graph_snapshots(label, created_at, payload) VALUES (?, ?, ?)",
                (label, now_iso(), payload),
            )

    def _stored_payload(self) -> dict[str, Any]:
        """The stored graph in ``graph_to_payload`` form, read from its rows."""
        nodes = []
        names: dict[int, str] = {}
        for row in self._conn.execute(
            "SELECT id, kind, name, qualified_name, source_uri, line_start, line_end, "
            "properties, source_text, valid_from, valid_to FROM nodes ORDER BY id"
        ):
            node = dict(row)
            names[node.pop("id")] = node["qualified_name"]
            node["properties"] = json.loads(node["properties"]) if node["properties"] else {}
            nodes.append(node)
        edges = []
        for source, target, kind, score, conf_class, properties, valid_from, valid_to in (
            self._conn.execute(
                "SELECT src_id, dst_id, kind, confidence, conf_class, properties, "
                "valid_from, valid_to FROM edges ORDER BY id"
            )
        ):
            if source not in names or target not in names:
                continue
            confidence = parse_confidence(conf_class, score)
            edges.append({
                "source": names[source],
                "target": names[target],
                "kind": kind,
                "confidence": confidence.value,
                "properties": edge_properties(properties, confidence, score),
                "valid_from": valid_from,
                "valid_to": valid_to,
            })
        return {"nodes": nodes, "edges": edges}

    def list_snapshots(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT label, created_at FROM graph_snapshots ORDER BY snapshot_id DESC"
        ).fetchall()
        return [{"label": row["label"], "created_at": row["created_at"]} for row in rows]

    def load_snapshot(self, label: str) -> Graph:
        row = self._conn.execute(
            "SELECT payload FROM graph_snapshots WHERE label = ?", (label,)
        ).fetchone()
        if row is None:
            raise KeyError(
                f"snapshot not found: {label} (updates save one only with --snapshot "
                "or GRAPHICIAN_SNAPSHOTS=1)"
            )
        payload = row["payload"]
        # Databases written by earlier versions hold uncompressed JSON text.
        if isinstance(payload, bytes):
            payload = zlib.decompress(payload)
        return graph_from_payload(json.loads(payload))

    def load_graph_at(self, revision: str) -> Graph:
        """Load a graph snapshot by commit/revision label."""
        if self.get_metadata("indexed_commit") == revision:
            return self.load_graph()
        return self.load_snapshot(revision)

    # ── Durable embeddings ──────────────────────────────────────────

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

    def embedding_stats(self) -> tuple[int, str | None]:
        """Rust-compatible embedding statistics alias."""
        return self.get_embedding_stats() or (0, None)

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

    # ── Status ───────────────────────────────────────────────────────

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

    def rebuild_fts(self) -> int:
        """Rebuild the durable FTS index and return indexed row count."""
        with self._conn:
            self._conn.execute("DELETE FROM nodes_fts")
            self._conn.execute(
                "INSERT INTO nodes_fts (rowid, kind, name, qualified_name) "
                "SELECT id, kind, name, qualified_name FROM nodes"
            )
        return int(self._conn.execute("SELECT COUNT(*) FROM nodes_fts").fetchone()[0])

    # ── FTS5 search / stats ────────────────────────────────────────

    def fts_stats(self) -> int:
        """Return the number of rows in the FTS5 index."""
        row = self._conn.execute("SELECT COUNT(*) as cnt FROM nodes_fts").fetchone()
        return row["cnt"] if row else 0

    def fts_search(self, query: str, limit: int = 20) -> list[tuple[str, float]]:
        """Full-text search via the FTS5 ``nodes_fts`` virtual table.

        Returns ``(qualified_name, bm25_score)`` pairs ordered by relevance
        (bm25 is negative; we negate so higher = better).
        Returns an empty list if the FTS table is not yet populated or the
        query contains no indexable tokens.

        Mirrors the Rust ``fts_search`` from ``persistence/database/mod.rs``.
        """
        if not query or not query.strip() or limit <= 0:
            return []

        from .fts import build_fts5_query

        safe_query = build_fts5_query(query)
        if not safe_query:
            return []

        try:
            sql = (
                "SELECT n.qualified_name, bm25(nodes_fts) "
                "FROM nodes_fts "
                "JOIN nodes n ON nodes_fts.rowid = n.id "
                "WHERE nodes_fts MATCH ? "
                "ORDER BY bm25(nodes_fts) "
                "LIMIT ?"
            )
            rows = self._conn.execute(sql, (safe_query, limit)).fetchall()
        except Exception:  # noqa: BLE001 -- FTS5 MATCH syntax errors vary by query content
            return []

        results: list[tuple[str, float]] = []
        for qname, score in rows:
            results.append((qname, score))
        return results

    # ── Temporal / versioned queries ───────────────────────────────

    def temporal_nodes(self) -> list[Node]:
        """Union of active nodes and archived (closed-out) rows.

        Mirrors the Rust ``temporal_nodes``.
        """
        out: list[Node] = []
        seen_qnames: set[str] = set()
        rows = self._conn.execute(
            "SELECT name, kind, qualified_name, source_uri, line_start, line_end, "
            "properties, valid_from, valid_to, source_text "
            "FROM nodes "
            "UNION ALL "
            "SELECT name, kind, qualified_name, source_uri, line_start, line_end, "
            "properties, valid_from, valid_to, source_text "
            "FROM node_versions"
        ).fetchall()
        # Sort so archived rows (valid_to is not None) come before active rows.
        # This way active rows overwrite archived ones (same qname).
        rows.sort(key=lambda r: r["valid_to"] is not None)
        for row in rows:
            qname = row["qualified_name"]
            if qname not in seen_qnames:
                seen_qnames.add(qname)
                out.append(self._row_to_node(row))
        return out

    def temporal_edges(self) -> list[tuple[str, str, Edge, str | None]]:
        """Union of active edges and archived rows (via JOIN + UNION).

        Returns list of ``(src_qname, dst_qname, Edge, source_uri | None)``.
        Mirrors the Rust ``temporal_edges``.
        """
        out: list[tuple[str, str, Edge, str | None]] = []
        seen: set[tuple[str, str, EdgeKind]] = set()

        rows = self._conn.execute(
            "SELECT s.qualified_name, d.qualified_name, e.kind, e.confidence, "
            "e.conf_class, e.properties, e.valid_from, e.valid_to, "
            "COALESCE(s.source_uri, d.source_uri) "
            "FROM edges e "
            "JOIN nodes s ON e.src_id = s.id "
            "JOIN nodes d ON e.dst_id = d.id "
            "UNION ALL "
            "SELECT src_qname, dst_qname, kind, confidence, conf_class, "
            "properties, valid_from, valid_to, source_uri "
            "FROM edge_versions"
        ).fetchall()
        for row in rows:
            src_qn = row[0]
            dst_qn = row[1]
            kind_str = row[2]
            conf_score = row[3]
            conf_class = row[4]
            props_str = row[5]
            valid_from = row[6]
            valid_to = row[7]
            source_uri = row[8]

            try:
                kind = EdgeKind(kind_str)
            except ValueError:
                continue
            confidence = parse_confidence(conf_class, conf_score)
            edge = Edge(
                kind=kind,
                confidence=confidence,
                properties=edge_properties(props_str, confidence, conf_score),
                valid_from=valid_from,
                valid_to=valid_to,
            )
            identity = (src_qn, dst_qn, kind)
            if identity not in seen:
                seen.add(identity)
                out.append((src_qn, dst_qn, edge, source_uri))
        return out

    def load_temporal(self) -> Graph:
        """Load a graph including archived (closed-out) rows from the version
        tables, so temporal diffs can see nodes/edges that are no longer
        active.

        Archived rows are inserted first and active rows last, so for a
        qualified name present in both the active state wins.

        Mirrors the Rust ``load_temporal``.
        """
        graph = Graph()

        # Load nodes: sorted so archived rows (valid_to set) come before
        # active rows — active rows overwrite.
        nodes = self.temporal_nodes()
        # Sort: archived (valid_to is not None) first, then active
        nodes.sort(key=lambda n: n.valid_to is not None)
        for node in nodes:
            graph.add_node(node)

        # Load edges: sorted so archived rows come first
        edges = self.temporal_edges()
        edges.sort(key=lambda e: e[2].valid_to is not None)
        for src_qn, dst_qn, edge, _ in edges:
            src = graph.find_by_qname(src_qn)
            dst = graph.find_by_qname(dst_qn)
            if src is not None and dst is not None:
                graph.add_edge(src, dst, edge)

        return graph

    def archive_nodes(self, nodes: list[Node], valid_to: str) -> None:
        """Archive nodes to the version table with a ``valid_to`` timestamp.

        Mirrors the Rust ``archive_nodes``.
        """
        if not nodes:
            return
        with self._conn:
            for node in nodes:
                props = json.dumps(node.properties)
                vf = node.valid_from or valid_to
                self._conn.execute(
                    "INSERT INTO node_versions "
                    "(kind, name, qualified_name, source_uri, line_start, "
                    "line_end, properties, valid_from, valid_to) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        node.kind.value,
                        node.name,
                        node.qualified_name,
                        node.source_uri,
                        node.line_start,
                        node.line_end,
                        props,
                        vf,
                        valid_to,
                    ),
                )

    def archive_edges(
        self,
        edges: list[tuple[str, str, Edge, str | None]],
        valid_to: str,
    ) -> None:
        """Archive edges to the version table with a ``valid_to`` timestamp.

        Args:
            edges: List of ``(src_qname, dst_qname, Edge, source_uri)``.
            valid_to: Timestamp to set on archived rows.

        Mirrors the Rust ``archive_edges``.
        """
        if not edges:
            return
        with self._conn:
            for src_qn, dst_qn, edge, source_uri in edges:
                props = json.dumps(edge.properties)
                vf = edge.valid_from or valid_to
                conf_class = edge.confidence.class_name() if hasattr(
                    edge.confidence, 'class_name'
                ) else confidence_class_name(edge.confidence)
                conf_score = edge.score()
                self._conn.execute(
                    "INSERT INTO edge_versions "
                    "(src_qname, dst_qname, kind, confidence, conf_class, "
                    "properties, source_uri, valid_from, valid_to) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        src_qn,
                        dst_qn,
                        edge.kind.value,
                        conf_score,
                        conf_class,
                        props,
                        source_uri,
                        vf,
                        valid_to,
                    ),
                )

    # ── Source-filtered reads ──────────────────────────────────────

    def active_nodes_for_sources(self, sources: list[str]) -> list[Node]:
        """Read active nodes whose ``source_uri`` matches any of the given sources.

        Returns unique nodes by qualified name (first occurrence wins).
        Mirrors the Rust ``active_nodes_for_sources``.
        """
        out: list[Node] = []
        seen: set[str] = set()
        sql = (
            "SELECT name, kind, qualified_name, source_uri, line_start, line_end, "
            "properties, valid_from, valid_to, source_text "
            "FROM nodes WHERE source_uri = ?"
        )
        for source in sources:
            rows = self._conn.execute(sql, (source,)).fetchall()
            for row in rows:
                node = self._row_to_node(row)
                if node.qualified_name not in seen:
                    seen.add(node.qualified_name)
                    out.append(node)
        return out

    def active_edges_for_sources(self, sources: list[str]) -> list[tuple[str, str, Edge, str | None]]:
        """Read active edges where at least one endpoint matches a given source.

        Returns unique edges by ``(src_qname, dst_qname, kind)``.
        Mirrors the Rust ``active_edges_for_sources``.
        """
        out: list[tuple[str, str, Edge, str | None]] = []
        seen: set[tuple[str, str, EdgeKind]] = set()
        sql = (
            "SELECT s.qualified_name, d.qualified_name, e.kind, e.confidence, "
            "e.conf_class, e.properties, e.valid_from, e.valid_to, "
            "COALESCE(s.source_uri, d.source_uri) "
            "FROM edges e "
            "JOIN nodes s ON e.src_id = s.id "
            "JOIN nodes d ON e.dst_id = d.id "
            "WHERE s.source_uri = ? OR d.source_uri = ?"
        )
        for source in sources:
            rows = self._conn.execute(sql, (source, source)).fetchall()
            for row in rows:
                src_qn = row[0]
                dst_qn = row[1]
                try:
                    kind = EdgeKind(row[2])
                except ValueError:
                    continue
                confidence = parse_confidence(row[4], row[3])
                edge = Edge(
                    kind=kind,
                    confidence=confidence,
                    properties=edge_properties(row[5], confidence, row[3]),
                    valid_from=row[6],
                    valid_to=row[7],
                )
                source_uri = row[8]
                identity = (src_qn, dst_qn, kind)
                if identity not in seen:
                    seen.add(identity)
                    out.append((src_qn, dst_qn, edge, source_uri))
        return out

    # ── Source deletion ────────────────────────────────────────────

    def delete_sources(self, sources: list[str]) -> None:
        """Delete all nodes, edges, FTS, embeddings, and file_state for
        the given source URIs.

        Mirrors the Rust ``delete_sources``.
        """
        with self._conn:
            for source in sources:
                self._conn.execute(
                    "DELETE FROM edges "
                    "WHERE src_id IN (SELECT id FROM nodes WHERE source_uri = ?) "
                    "   OR dst_id IN (SELECT id FROM nodes WHERE source_uri = ?)",
                    (source, source),
                )
                self._conn.execute(
                    "DELETE FROM nodes_fts WHERE rowid IN "
                    "(SELECT id FROM nodes WHERE source_uri = ?)",
                    (source,),
                )
                self._conn.execute(
                    "DELETE FROM embeddings WHERE node_id IN "
                    "(SELECT id FROM nodes WHERE source_uri = ?)",
                    (source,),
                )
                self._invalidate_embeddings_cache()
                self._conn.execute(
                    "DELETE FROM nodes WHERE source_uri = ?",
                    (source,),
                )
                self._conn.execute(
                    "DELETE FROM file_state WHERE path = ?",
                    (source,),
                )

    # ── Semantic search ────────────────────────────────────────────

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

    def _invalidate_embeddings_cache(self) -> None:
        cache = getattr(self, "_embedding_matrix_cache", None)
        if cache is not None:
            cache.clear()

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
            models = [row[0] for row in self._conn.execute(
                "SELECT DISTINCT model FROM embeddings ORDER BY model"
            )]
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
        query_array = np.asarray(query_vector, dtype=np.float64)
        query_norm = float(np.linalg.norm(query_array))
        if query_norm == 0.0:
            return []

        # Decoded vectors are cached per model for the life of this store
        # instance: re-fetching and re-decoding ~16k BLOBs on every query
        # dominated fused-search latency. Any write to the embeddings table
        # invalidates the cache (see _invalidate_embeddings_cache call sites).
        cache = self._embedding_cache()
        entry = cache.get(model)
        if entry is None:
            rows = self._conn.execute(
                "SELECT n.qualified_name, e.vector FROM embeddings e "
                "JOIN nodes n ON e.node_id = n.id "
                "WHERE e.model = ? AND n.qualified_name NOT LIKE 'call::%' "
                "ORDER BY n.qualified_name",
                (model,),
            )
            # Row validation matches the previous pure-Python path: empty or
            # malformed blobs are skipped, wrong-dimension blobs are an error.
            expected_bytes = dimension * 8
            cached_names: list[str] = []
            blocks: list[Any] = []
            for qname, blob in rows:
                if not blob or len(blob) % 8 != 0:
                    continue
                if len(blob) != expected_bytes:
                    rows.close()
                    raise ValueError("query_vector dimension does not match stored model")
                cached_names.append(qname)
                blocks.append(np.frombuffer(bytes(blob), dtype="<f8"))
            rows.close()
            if blocks:
                matrix = np.stack(blocks)
                norms = np.linalg.norm(matrix, axis=1)
            else:
                matrix = np.empty((0, dimension), dtype=np.float64)
                norms = np.empty(0, dtype=np.float64)
            entry = (cached_names, matrix, norms)
            cache[model] = entry
        cached_names, matrix, norms = entry
        if matrix.shape[1] != dimension:
            raise ValueError("query_vector dimension does not match stored model")

        def candidates():
            # Score in bounded chunks; zero-norm or non-finite rows score 0.0
            # (below the threshold).
            for start in range(0, len(cached_names), _EMBEDDING_SCORE_CHUNK):
                stop = start + _EMBEDDING_SCORE_CHUNK
                block = matrix[start:stop]
                with np.errstate(divide="ignore", invalid="ignore"):
                    scores = (block @ query_array) / (norms[start:stop] * query_norm)
                scores = np.where(np.isfinite(scores), scores, 0.0)
                for qname, score in zip(
                    cached_names[start:stop], map(float, scores.tolist()), strict=True
                ):
                    if score >= _EMBEDDING_SCORE_THRESHOLD:
                        yield qname, score

        return heapq.nlargest(limit, candidates(), key=lambda item: item[1])

    # ── Embedding rebuild ──────────────────────────────────────────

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

    @property
    def conn(self) -> sqlite3.Connection:
        """Raw SQLite connection for temporal and differential queries.

        Mirrors the Rust ``conn`` accessor.
        """
        return self._conn

    @classmethod
    def open_in_memory(cls) -> GraphStore:
        """Open an in-memory SQLite database for testing.

        Mirrors the Rust ``open_in_memory``.
        """
        import sqlite3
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

    def __enter__(self) -> GraphStore:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _resolve_qname(self, qname: str) -> int | None:
        """Resolve a qualified name to its database ID."""
        row = self._conn.execute(
            "SELECT id FROM nodes WHERE qualified_name = ?", (qname,)
        ).fetchone()
        return row["id"] if row else None
