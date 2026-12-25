"""Keep labelled snapshots and earlier versions of nodes and edges."""

from __future__ import annotations

import json
import zlib
from typing import Any

from ..core.edge import Edge, EdgeKind
from ..core.gc_pause import gc_paused
from ..core.graph import Graph
from ..core.node import Node
from .graph_reader import GraphReader
from .records import parse_confidence
from .utils import (
    confidence_class_name,
    edge_properties,
    graph_from_payload,
    graph_to_payload,
    now_iso,
)


class HistoryStore(GraphReader):
    """Snapshots and temporal queries."""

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
