"""Impact analysis engine: reverse graph walk and scoring."""

from __future__ import annotations

from ...core.edge import EdgeKind
from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import NodeKind
from .types import ImpactHit, ImpactQuery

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
        node = graph.node_by_value(nid_val)
        if node is None:
            continue
        hits.append(ImpactHit(
            id=NodeId(nid_val),
            score=_NODE_KIND_BOOST.get(node.kind, 0.8) / (1.0 + cost),
            distance=distance,
            via=[EdgeKind(kind) for kind in via],
            node=node,
        ))
    hits.sort(key=lambda hit: (-hit.score, hit.distance))
    return hits[:query.limit]
