"""Louvain algorithm — standard multi-level modularity optimization.

Mirrors the Rust ``louvain.rs`` module. Implements:
- Full multi-level modularity optimization (not a thin NetworkX wrapper)
- Edge kind weights and ambiguous edge down-weighting
- Modularity gain with degree/size tracking for O(E) per pass
- Configurable resolution and objectives
"""


from __future__ import annotations

from typing import Any

from ...core.graph import Graph
from ...core.id import NodeId
from .core import (
    CommunityOptions,
)
from .utils import _community_report


def louvain(
    graph: Graph,
    options: CommunityOptions | None = None,
) -> dict[NodeId, int]:
    """Louvain community detection with full multi-level optimization.

    Mirrors Rust ``louvain`` (louvain.rs:5-7).

    Args:
        graph: The code graph.
        options: Detection options. Defaults to CommunityOptions().

    Returns:
        Mapping from node id to community label.
    """
    if options is None:
        options = CommunityOptions()
    return louvain_with_options(graph, options)


def louvain_with_options(graph: Graph, options: CommunityOptions) -> dict[NodeId, int]:
    """Run the required native Louvain engine."""
    from .native import detect_native
    return detect_native(graph, options, "louvain")


def detect_communities(
    graph: Graph,
    algorithm: str = "louvain",
) -> dict[str, Any]:
    """Detect communities using Louvain, Leiden, or Infomap.

    Returns community assignments, quality metrics, and cross-community edges.
    """
    if algorithm == "louvain":
        communities = louvain_with_options(graph, CommunityOptions())
    elif algorithm == "leiden":
        from .leiden import leiden_with_options
        communities = leiden_with_options(graph, CommunityOptions())
    elif algorithm == "infomap":
        from .infomap import infomap_with_options
        communities = infomap_with_options(graph, CommunityOptions())
    else:
        raise ValueError(f"Unknown community algorithm: {algorithm}")
    return _community_report(graph, algorithm, communities)
