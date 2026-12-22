"""Leiden algorithm — Louvain with refinement for guaranteed
well-connected communities.

Mirrors the Rust ``leiden.rs`` module. This is a full multi-level
implementation with:
- Multi-level Louvain as base
- Leiden-style refinement: local-move within communities with
  well-connectedness threshold
- Connectivity enforcement via undirected BFS
- Modularity gain tracking for O(E) per pass
"""


from __future__ import annotations

from typing import Any

from ...core.graph import Graph
from ...core.id import NodeId
from .core import (
    CommunityOptions,
)
from .utils import _find_cross_community_edges, _modularity, _node_summary, _to_networkx


def leiden(
    graph: Graph,
    options: CommunityOptions | None = None,
) -> dict[NodeId, int]:
    """Leiden algorithm — Louvain with refinement.

    Guarantees well-connected communities by refining each partition
    to split poorly connected nodes.

    Mirrors Rust ``leiden`` (leiden.rs:5-7).

    Args:
        graph: The code graph.
        options: Detection options. Defaults to CommunityOptions().

    Returns:
        Mapping from node id to community label.
    """
    if options is None:
        options = CommunityOptions()
    return leiden_with_options(graph, options)


def leiden_with_options(graph: Graph, options: CommunityOptions) -> dict[NodeId, int]:
    """Run the required native Leiden engine."""
    from .native import detect_native
    return detect_native(graph, options, "leiden")


def detect_communities(
    graph: Graph,
    algorithm: str = "leiden",
) -> dict[str, Any]:
    """Detect communities using Leiden algorithm.

    Returns community assignments, quality metrics, and cross-community edges.
    """
    communities = leiden_with_options(graph, CommunityOptions())

    set_communities: dict[int, set[int]] = {}
    for node_id, community_id in communities.items():
        set_communities.setdefault(community_id, set()).add(node_id.value)

    ug = _to_networkx(graph).to_undirected()
    quality = _modularity(ug, set_communities)
    cross_edges = _find_cross_community_edges(graph, set_communities)

    return {
        "algorithm": algorithm,
        "quality": quality,
        "community_count": len(set_communities),
        "communities": [
            {
                "id": cid,
                "size": len(nodes),
                "nodes": [
                    _node_summary(graph, nid)
                    for nid in sorted(list(nodes))[:20]
                ],
            }
            for cid, nodes in sorted(set_communities.items())
        ],
        "cross_community_edges": cross_edges,
    }
