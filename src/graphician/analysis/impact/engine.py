"""Impact analysis engine: reverse graph walk and scoring."""

from __future__ import annotations

from typing import Any

from ...core.edge import EdgeKind
from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import Node, NodeKind
from ..paths import _IMPACT_EDGE_COST as _IMPACT_EDGE_COST_MAP
from ..paths import _NODE_KIND_BOOST as _NODE_KIND_BOOST_MAP
from .types import ImpactHit, ImpactQuery


def find_impact(graph: Graph, query: ImpactQuery) -> list[ImpactHit]:
    """Walk the reverse graph from *query.seed_id* and rank nodes that
    can reach it.

    Returns hits sorted by score descending (highest impact first).
    """
    from ..native import native_graph

    snapshot = native_graph(graph)
    hits: list[ImpactHit] = []
    for nid_val, cost, distance, via in snapshot.impact(
        query.seed_id.value, query.max_hops
    ):
        node = graph.node(NodeId(nid_val))
        if node is None:
            continue
        hits.append(ImpactHit(
            id=NodeId(nid_val),
            score=_compute_score(node, NodeId(nid_val), cost, distance),
            distance=distance,
            via=[EdgeKind(kind) for kind in via],
            node=node,
        ))
    hits.sort(key=lambda hit: (-hit.score, hit.distance))
    return hits[:query.limit]


_FORWARD_IMPACT_COST: dict[EdgeKind, float] = {
    EdgeKind.CALLS: 2.25,
    EdgeKind.IMPORTS: 2.5,
    EdgeKind.DEPENDS_ON: 2.5,
    EdgeKind.INHERITS: 1.75,
    EdgeKind.IMPLEMENTS: 1.75,
    EdgeKind.DATA_FLOW: 2.0,
    EdgeKind.READS_WRITES: 2.0,
}


def _impact_cost(edge: Any) -> float:
    """Cost to traverse an edge in reverse impact walk."""
    return _IMPACT_EDGE_COST_MAP.get(edge.kind, 1.5) / max(edge.score(), 0.05)


def _forward_impact_cost(edge: Any) -> float | None:
    """Cost for conservative forward traversal from a changed symbol."""
    base = _FORWARD_IMPACT_COST.get(edge.kind)
    if base is None:
        return None
    return base / max(edge.score(), 0.05)


def _node_kind_boost(kind: NodeKind) -> float:
    """Impact ranking boost for node kinds."""
    return _NODE_KIND_BOOST_MAP.get(kind, 0.8)


def _compute_score(node: Node, nid: NodeId, cost: float, distance: int) -> float:
    """Compute impact score from cost and node kind."""
    return _node_kind_boost(node.kind) / (1.0 + cost)
