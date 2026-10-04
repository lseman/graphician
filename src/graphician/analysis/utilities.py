"""Shared utilities and backward-compatible wrappers for structural analysis.

Provides qualified-name resolution, graph summaries, rename preview, dead code
detection, and call-resolution statistics.
"""

from __future__ import annotations

from typing import Any

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from .refactoring.engine import find_dead_code as _refactor_find_dead_code
from .refactoring.engine import rename_preview as _refactor_rename_preview


def graph_summary(
    graph: Graph,
    *,
    include_sources: bool = False,
) -> dict[str, Any]:
    """Generate a summary of the graph structure.

    Args:
        graph: The code graph to summarize.
        include_sources: If True, include per-source-node counts and top sources.

    Returns:
        A dict with node_count, edge_count, kind_counts (list of {kind, count}),
        and optionally top_sources (list of {source, nodes}).
    """
    kind_counts: dict[str, int] = {}
    source_counts: dict[str, int] = {}

    for _, node in graph.nodes():
        kind = str(node.kind)
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
        if node.source_uri:
            source_counts[node.source_uri] = source_counts.get(node.source_uri, 0) + 1

    edge_count = graph.edge_count()

    result: dict[str, Any] = {
        "node_count": graph.node_count(),
        "edge_count": edge_count,
        "kind_counts": sorted(kind_counts.items(), key=lambda x: -x[1]),
    }

    if include_sources:
        top_sources = sorted(source_counts.items(), key=lambda x: -x[1])[:5]
        result["top_sources"] = [
            {"source": source, "nodes": count} for source, count in top_sources
        ]

    return result


def _qname_or_placeholder(graph: Graph, node_id: int) -> str:
    """Resolve a node's qualified name, or a `node:<id>` placeholder if missing."""
    node = graph.node(NodeId(node_id))
    return node.qualified_name if node is not None else f"node:{node_id}"


def rename_preview(graph: Graph, qname: str, new_name: str) -> dict[str, Any] | None:
    """Preview rename of a symbol without modifying the graph.

    Backward-compatible wrapper around refactoring.rename_preview.
    Returns dict format for API compatibility.
    """
    result = _refactor_rename_preview(graph, qname, new_name)
    if result is None:
        return None
    return result.to_dict()


def find_dead_code(graph: Graph, limit: int = 100) -> dict[str, Any]:
    """Find dead code: functions/classes with no callers, no test refs, no importers.

    Backward-compatible wrapper around refactoring.find_dead_code.
    Returns dict format for API compatibility.
    """
    dead = _refactor_find_dead_code(graph, limit=limit)
    return {"dead_code": dead, "total": len(dead)}


def call_resolution_stats(graph: Graph) -> dict[str, Any]:
    """Call-resolution coverage: how many Calls edges land on real
    definitions versus unresolved call::* placeholders.

    Returns a dict with resolved, unresolved, total, and rate.
    A low rate means many call sites dead-end at placeholders.
    """
    resolved = 0
    unresolved = 0
    for _, _src, dst, edge in graph.edges():
        if edge.kind != EdgeKind.CALLS:
            continue
        dst_node = graph.node(dst)
        is_placeholder = (
            dst_node is not None
            and dst_node.qualified_name.startswith("call::")
        )
        if is_placeholder:
            unresolved += 1
        else:
            resolved += 1

    total = resolved + unresolved
    rate = resolved / total if total > 0 else 1.0

    return {
        "resolved": resolved,
        "unresolved": unresolved,
        "total": total,
        "rate": round(rate, 4),
    }
