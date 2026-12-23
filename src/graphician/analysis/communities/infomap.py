"""Infomap algorithm — LMDL description-length optimization via random walks.

Mirrors the Rust ``infomap.rs`` module. This is the most sophisticated
algorithm in the suite:
- Multi-level aggregation with LMDL acceptance/rejection
- Random-walk initialization with deterministic LCG
- LMDL-based local-move with incremental delta computation
- Leiden-style refinement within communities
- O(degree) per-node LMDL delta (only two communities re-evaluated)
"""


from __future__ import annotations

from typing import Any

from ...core.graph import Graph
from ...core.id import NodeId
from .core import (
    CommunityOptions,
)
from .utils import _community_report


def infomap(
    graph: Graph,
    options: CommunityOptions | None = None,
) -> dict[NodeId, int]:
    """Infomap community detection with LMDL optimization.

    Mirrors Rust ``infomap`` (infomap.rs:6-8).

    Runs multi-level Infomap with random-walk initialization,
    LMDL-based local-move, and Leiden-style refinement.

    Args:
        graph: The code graph.
        options: Detection options. Defaults to CommunityOptions().

    Returns:
        Mapping from node id to community label.
    """
    if options is None:
        options = CommunityOptions()
    return infomap_with_options(graph, options)


def infomap_with_options(graph: Graph, options: CommunityOptions) -> dict[NodeId, int]:
    """Run the required native Infomap engine."""
    from .native import detect_native
    return detect_native(graph, options, "infomap")


def detect_communities(
    graph: Graph,
    algorithm: str = "infomap",
) -> dict[str, Any]:
    """Detect communities using Infomap algorithm.

    Returns community assignments, quality metrics, and cross-community edges.
    """
    assignments = infomap_with_options(graph, CommunityOptions())
    return _community_report(graph, algorithm, assignments)
