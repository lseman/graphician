"""Search utility functions."""

from __future__ import annotations

from typing import Any

from ..utilities import graph_summary


def _graph_summary(graph) -> dict[str, Any]:
    """Generate a brief summary of the graph structure.

    Backward-compatible wrapper around utilities.graph_summary.
    Returns legacy key names for API compatibility.
    """
    summary = graph_summary(graph, include_sources=False)
    return {
        "total_nodes": summary["node_count"],
        "total_edges": summary["edge_count"],
        "node_kinds": dict(summary["kind_counts"]),
    }
