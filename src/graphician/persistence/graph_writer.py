"""Save graphs in full or incrementally, keeping embeddings and enrichments."""

from __future__ import annotations

import json
import logging
from typing import Any

from ..core.edge import Edge, EdgeKind
from ..core.gc_pause import gc_paused
from ..core.graph import Graph
from .embedding_store import EmbeddingStore
from .embeddings.local import DEFAULT_EMBEDDING_MODEL
from .records import ENRICHMENTS, parse_confidence
from .utils import confidence_class_name, edge_properties, now_iso, now_unix

logger = logging.getLogger(__name__)


class GraphWriter(EmbeddingStore):
    """Write access to current nodes and edges."""

    @gc_paused()
    def save_graph(self, graph: Graph, file_hashes: dict[str, str] | None = None) -> None:
        """Save a complete graph to the database.

        Clears existing data and re-inserts everything.
        """
        logger.info("Saving graph with %d nodes, %d edges", graph.node_count(), graph.edge_count())
        self._clear_update_marker()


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
        marked = " OR ".join("e.properties LIKE ?" for _ in ENRICHMENTS)
        rows = self._conn.execute(
            f"""SELECT s.qualified_name, s.source_uri, d.qualified_name, e.kind,
                       e.confidence, e.conf_class, e.properties, e.valid_from
                FROM edges e JOIN nodes s ON s.id = e.src_id JOIN nodes d ON d.id = e.dst_id
                WHERE {marked}""",
            [f'%"{name}"%' for name in ENRICHMENTS],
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
