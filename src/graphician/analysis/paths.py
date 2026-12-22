"""Constrained path enumeration and traversal helpers.

``find_paths`` enumerates simple paths between two nodes (or from a
source to any node) under three constraints:

- ``max_hops`` — drop paths longer than this (BFS bound).
- ``edge_kinds`` — restrict traversal to specific edge kinds.
- ``min_confidence`` — drop edges whose confidence score is below this
  threshold.

``find_top_paths`` uses Dijkstra-style priority search with edge-kind
weights and diversity scoring to return the best weighted paths.

``callees_of`` / ``callers_of`` walk the graph following outgoing
``Calls`` / incoming ``Calls`` edges, returning all reachable nodes.

``max_depth_from`` computes the greatest hop count reachable from a
node, optionally restricted to specific edge kinds.

Optimized versions use numpy for batch operations.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind


@dataclass
class PathQuery:
    """Parameters for constrained path enumeration."""
    from_id: NodeId
    to_id: NodeId | None = None
    max_hops: int = 6
    edge_kinds: list[EdgeKind] | None = None
    min_confidence: float = 0.0


@dataclass
class WeightedPath:
    """A path with a cumulative traversal cost."""
    nodes: list[NodeId]
    cost: float
    edges: list[tuple[EdgeKind, float]] = field(default_factory=list)

    @property
    def hop_count(self) -> int:
        return len(self.nodes) - 1


# ── Edge kind weights ────────────────────────────────────────────────

_PATH_EDGE_COST: dict[EdgeKind, float] = {
    EdgeKind.DEFINES: 0.35,
    EdgeKind.CALLS: 1.0,
    EdgeKind.IMPORTS: 1.35,
    EdgeKind.DEPENDS_ON: 1.35,
    EdgeKind.INHERITS: 0.8,
    EdgeKind.IMPLEMENTS: 0.8,
    EdgeKind.DATA_FLOW: 0.5,
    EdgeKind.READS_WRITES: 0.9,
    EdgeKind.TESTED_BY: 1.8,
    EdgeKind.MEMBER_OF: 3.0,
    EdgeKind.ENTRY_OF: 3.0,
    EdgeKind.DESCRIBES: 1.1,
    EdgeKind.DOCUMENTED_BY: 1.1,
    EdgeKind.MENTIONS: 1.7,
    EdgeKind.ILLUSTRATES: 1.7,
    EdgeKind.SIMILAR_TO: 2.0,
    EdgeKind.RATIONALE_FOR: 2.0,
}

_IMPACT_EDGE_COST: dict[EdgeKind, float] = {
    EdgeKind.CALLS: 1.0,
    EdgeKind.DEFINES: 1.25,
    EdgeKind.IMPORTS: 1.6,
    EdgeKind.DEPENDS_ON: 1.6,
    EdgeKind.INHERITS: 0.75,
    EdgeKind.IMPLEMENTS: 0.75,
    EdgeKind.DATA_FLOW: 0.8,
    EdgeKind.READS_WRITES: 0.9,
    EdgeKind.TESTED_BY: 1.1,
    EdgeKind.MEMBER_OF: 5.0,
    EdgeKind.ENTRY_OF: 5.0,
    EdgeKind.DESCRIBES: 1.2,
    EdgeKind.DOCUMENTED_BY: 1.2,
    EdgeKind.MENTIONS: 1.8,
    EdgeKind.ILLUSTRATES: 1.8,
    EdgeKind.SIMILAR_TO: 2.0,
    EdgeKind.RATIONALE_FOR: 2.0,
}

_NODE_KIND_BOOST: dict[NodeKind, float] = {
    NodeKind.FUNCTION: 1.3,
    NodeKind.METHOD: 1.3,
    NodeKind.CLASS: 1.3,
    NodeKind.TYPE: 1.3,
    NodeKind.TRAIT: 1.2,
    NodeKind.IMPL: 1.2,
    NodeKind.FILE: 0.95,
    NodeKind.MODULE: 0.95,
    NodeKind.DOCUMENT: 0.85,
    NodeKind.SECTION: 0.85,
    NodeKind.CONCEPT: 0.85,
    NodeKind.DIAGRAM: 0.75,
    NodeKind.IMAGE: 0.75,
    NodeKind.VARIABLE: 0.7,
    NodeKind.COMMIT: 0.7,
    NodeKind.AUTHOR: 0.7,
    NodeKind.HYPEREDGE: 0.7,
    NodeKind.FLOW: 0.4,
    NodeKind.PACKAGE: 0.95,
}


def _path_edge_cost(kind: EdgeKind, confidence: float) -> float:
    """Cost to traverse an edge (lower = more preferred for top paths)."""
    return _PATH_EDGE_COST.get(kind, 1.5) / max(confidence, 0.05)


def _impact_edge_cost(kind: EdgeKind, confidence: float) -> float:
    """Cost for impact analysis (higher = more cost to traverse)."""
    return _IMPACT_EDGE_COST.get(kind, 1.5) / max(confidence, 0.05)


def _node_kind_boost(kind: NodeKind) -> float:
    """Impact ranking boost for node kinds."""
    return _NODE_KIND_BOOST.get(kind, 0.8)


# ── Path enumeration ─────────────────────────────────────────────────

def find_paths(graph: Graph, q: PathQuery) -> list[list[NodeId]]:
    """Enumerate simple paths from ``q.from_id`` to ``q.to_id`` (or any
    node if ``to_id`` is ``None``) under the query's constraints.

    Returns paths as lists of node IDs.
    """
    from .native import native_graph

    snapshot = native_graph(graph)
    paths = snapshot.paths(
        q.from_id.value,
        q.to_id.value if q.to_id is not None else None,
        q.max_hops,
        [kind.value for kind in q.edge_kinds] if q.edge_kinds else None,
        q.min_confidence,
    )
    return [[NodeId(node_id) for node_id in path] for path in paths]


def find_top_paths(
    graph: Graph,
    q: PathQuery,
    limit: int = 10,
    expansion_budget: int = 200_000,
) -> list[WeightedPath]:
    """Dijkstra-style path search returning the best weighted paths.

    Uses edge-kind-dependent costs and diversity scoring to avoid
    returning multiple nearly-identical paths.

    The search is bounded: each node is expanded at most ``limit``
    times and total expansions never exceed ``expansion_budget``, so
    the function terminates quickly even on dense graphs where the
    number of simple paths is exponential.
    """
    from .native import native_graph

    snapshot = native_graph(graph)
    edge_kinds = [k.value for k in q.edge_kinds] if q.edge_kinds else None
    target_id = q.to_id.value if q.to_id is not None else None
    raw = snapshot.top_paths(
        q.from_id.value,
        target_id,
        q.max_hops,
        edge_kinds,
        q.min_confidence,
        limit,
        expansion_budget,
    )
    results: list[WeightedPath] = []
    for node_ids, cost, edge_info in raw:
        native_edges: list[tuple[EdgeKind, float]] = [
            (EdgeKind(e), c) for e, c in edge_info
        ]
        results.append(WeightedPath(
            nodes=[NodeId(nid) for nid in node_ids],
            cost=float(cost),
            edges=native_edges,
        ))
    return results




# ── Traversal helpers ────────────────────────────────────────────────

def callees_of(graph: Graph, node_id: NodeId, max_hops: int = 6) -> list[NodeId]:
    """Return all nodes reachable from *node_id* via outgoing ``Calls``
    edges, up to *max_hops*."""
    from .native import native_graph

    snapshot = native_graph(graph)
    return [NodeId(value) for value in snapshot.traverse(
        node_id.value, EdgeKind.CALLS.value, False, max_hops
    )]


def callers_of(
    graph: Graph,
    node_id: NodeId,
    max_hops: int = 6,
    min_confidence: float = 0.5,
) -> list[NodeId]:
    """Return all nodes that can reach *node_id* via ``Calls`` edges
    (incoming ``Calls``).

    Args:
        graph: The code graph.
        node_id: The target node to find callers for.
        max_hops: Maximum traversal depth.
        min_confidence: Minimum edge confidence to follow.  Ambiguous
            edges (confidence ≈ 0) are always excluded.
    """
    from .native import native_graph

    snapshot = native_graph(graph)
    return [NodeId(value) for value in snapshot.traverse(
        node_id.value, EdgeKind.CALLS.value, True, max_hops, min_confidence
    )]


def max_depth_from(graph: Graph, node_id: NodeId, max_hops: int = 20) -> int:
    """Return the greatest hop count reachable from *node_id* via
    outgoing edges (0 if no outgoing edges)."""
    from .native import native_graph

    snapshot = native_graph(graph)
    return snapshot.max_depth(node_id.value, max_hops)
