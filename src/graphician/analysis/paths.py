"""Graph traversal and path queries backed by the native graph snapshot."""

from dataclasses import dataclass, field
from math import isfinite

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from .native import native_graph


@dataclass(frozen=True, slots=True)
class PathQuery:
    """A reusable query for both simple and weighted paths.

    With no target, paths may end at any reachable node. None accepts every
    edge kind. An empty collection accepts no edges.
    """

    from_id: NodeId
    to_id: NodeId | None = None
    max_hops: int = 6
    edge_kinds: tuple[EdgeKind, ...] | None = None
    min_confidence: float = 0.0

    def __post_init__(self) -> None:
        if self.max_hops < 0:
            raise ValueError("max_hops must be nonnegative")
        if not isfinite(self.min_confidence) or not 0 <= self.min_confidence <= 1:
            raise ValueError("min_confidence must be between 0 and 1")


@dataclass(slots=True)
class WeightedPath:
    """A path with a cumulative traversal cost."""
    nodes: list[NodeId]
    cost: float
    edges: list[tuple[EdgeKind, float]] = field(default_factory=list)

    @property
    def hop_count(self) -> int:
        return len(self.nodes) - 1


def find_paths(graph: Graph, query: PathQuery) -> list[list[NodeId]]:
    """Enumerate nonempty simple paths that satisfy the query."""
    return [[NodeId(nid) for nid in path] for path in native_graph(graph).paths(query)]


def find_top_paths(
    graph: Graph,
    query: PathQuery,
    *,
    limit: int = 10,
    expansion_budget: int = 200_000,
) -> list[WeightedPath]:
    """Rank paths by cost and diversity within the expansion budget."""
    rows = native_graph(graph).top_paths(query, limit=limit, expansion_budget=expansion_budget)
    return [
        WeightedPath(
            nodes=[NodeId(nid) for nid in nodes],
            cost=cost,
            edges=[(EdgeKind(kind), confidence) for kind, confidence in edges],
        )
        for nodes, cost, edges in rows
    ]


def callees_of(graph: Graph, node_id: NodeId, max_hops: int = 6) -> list[NodeId]:
    """Return all nodes reachable from *node_id* via outgoing ``Calls``
    edges, up to *max_hops*."""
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
    snapshot = native_graph(graph)
    return [NodeId(value) for value in snapshot.traverse(
        node_id.value, EdgeKind.CALLS.value, True, max_hops, min_confidence
    )]


def max_depth_from(graph: Graph, node_id: NodeId, max_hops: int = 20) -> int:
    """Return the greatest hop count reachable from *node_id* via
    outgoing edges (0 if no outgoing edges)."""
    snapshot = native_graph(graph)
    return snapshot.max_depth(node_id.value, max_hops)
