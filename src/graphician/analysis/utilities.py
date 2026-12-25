"""Shared structural summaries and call-resolution statistics.

Provides qualified-name resolution, graph summaries, rename preview, dead code
detection, and call-resolution statistics.
"""

from __future__ import annotations

from typing import Any

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind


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


def call_resolution_stats(graph: Graph) -> dict[str, Any]:
    """Count where Calls edges end: in the project, in a library, or nowhere.

    ``rate`` covers all calls. An unresolved call is ``external`` when no
    project definition has its name, so no resolver could link it. The
    remaining ``unlinked`` calls might reach the project, and ``project_rate``
    is the share of possible project calls that were linked.
    """
    defined = {
        node.name for _, node in graph.nodes()
        if node.kind in {NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS, NodeKind.TYPE}
        and node.source_uri and not node.properties.get("is_stub")
        and not node.qualified_name.startswith(("call::", "stub::", "type::"))
    }
    project = library = external = unlinked = 0
    for _, _, target, _ in graph.edges_of_kind(EdgeKind.CALLS):
        node = graph.node(target)
        name = node.qualified_name if node is not None else ""
        if name.startswith("call::"):
            if name[len("call::"):] in defined:
                unlinked += 1
            else:
                external += 1
        elif name.startswith("stub::"):
            library += 1
        else:
            project += 1

    resolved, unresolved = project + library, external + unlinked
    total = resolved + unresolved
    return {
        "resolved": resolved,
        "unresolved": unresolved,
        "total": total,
        "rate": round(resolved / total, 4) if total else 1.0,
        "project": project,
        "library": library,
        "external": external,
        "unlinked": unlinked,
        "project_rate": round(project / (project + unlinked), 4) if project + unlinked else 1.0,
    }
