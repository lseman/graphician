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
from .utils import _community_report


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
    return _community_report(graph, algorithm, communities)
