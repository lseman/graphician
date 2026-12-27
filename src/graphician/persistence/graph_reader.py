"""Load the current graph, or the part a query needs."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

from ..core.edge import Edge, EdgeKind
from ..core.gc_pause import gc_paused
from ..core.graph import Graph
from ..core.node import Node, NodeKind
from .connection import StoreConnection
from .records import parse_confidence, restored_edges
from .utils import edge_properties

logger = logging.getLogger(__name__)


class GraphReader(StoreConnection):
    """Read access to current nodes and edges."""

    @gc_paused()
    def load_search_graph(self) -> Graph:
        """Load every node, in canonical order, for edge-independent search.

        Source bodies, properties and node IDs match ``load_graph``. This view
        deliberately has no edges and must not be used for graph traversal.
        """
        return self._load_nodes(map_ids=False)[0]

    def prepare_search(self) -> None:
        """Refresh durable lexical fields after a graph publication."""
        from .search_projection import ensure_projection
        ensure_projection(self)

    def load_query_graph(self, query: str, *, with_edges: bool = False) -> Graph:
        """Hydrate query candidates and, optionally, their snapshot neighborhoods."""
        if self._conn.in_transaction:
            # A separate snapshot cannot see the caller's unpublished writes.
            return self.load_graph() if with_edges else self.load_search_graph()
        from ..analysis.search.vocabulary import _extract_query_identifiers
        # Preserve the general path for unusually large Boolean expressions,
        # rather than approaching SQLite's expression-depth/parameter limits.
        if len(set(_extract_query_identifiers(query))) > 64:
            return self.load_graph() if with_edges else self.load_search_graph()
        filename = self._conn.execute("PRAGMA database_list").fetchone()[2]
        if not filename:
            return self.load_graph() if with_edges else self.load_search_graph()
        from .search_projection import (
            NeighborhoodProjection,
            ProjectionStaleError,
            SearchProjection,
        )
        for _ in range(3):
            self.prepare_search()
            try:
                return (NeighborhoodProjection if with_edges else SearchProjection)(self, filename, query)
            except ProjectionStaleError:
                continue
        return self.load_graph() if with_edges else self.load_search_graph()

    def _load_nodes(self, *, map_ids: bool = True) -> tuple[Graph, dict[int, int]]:
        """Load nodes and map database IDs to graph node indexes."""
        graph = Graph()
        index: dict[int, int] = {}
        paths: dict[str | None, str | None] = {}
        revisions: dict[str | None, str | None] = {}
        kinds: dict[str, NodeKind] = {}
        rows = self._conn.execute(
            "SELECT id,kind,name,qualified_name,source_uri,line_start,line_end,properties,"
            "valid_from,valid_to,source_text FROM nodes ORDER BY id"
        )
        rows.row_factory = None

        def nodes() -> Iterator[Node]:
            for ordinal, row in enumerate(rows):
                db_id, kind, name, qname, uri, start, end, props, since, until, body = row
                if kind not in kinds:
                    kinds[kind] = NodeKind(kind)
                if map_ids:
                    index[db_id] = ordinal
                yield Node(
                    kind=kinds[kind], name=name, qualified_name=qname,
                    source_uri=paths.setdefault(uri, uri), line_start=start, line_end=end,
                    properties=json.loads(props) if props else {},
                    valid_from=revisions.setdefault(since, since),
                    valid_to=revisions.setdefault(until, until), source_text=body,
                )

        graph.extend_nodes(nodes())
        return graph, index

    @gc_paused()
    def load_graph(self) -> Graph:
        """Load a graph from the database."""
        graph, index = self._load_nodes()
        rows = self._conn.execute(
            "SELECT src_id, dst_id, kind, conf_class, confidence, properties, valid_from, valid_to "
            "FROM edges ORDER BY id"
        )
        rows.row_factory = None
        graph.extend_edges(
            (index.get(source), index.get(target), edge)
            for source, target, edge in restored_edges(rows)
        )
        logger.info("Loaded graph: %d nodes, %d edges", graph.node_count(), graph.edge_count())
        return graph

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
