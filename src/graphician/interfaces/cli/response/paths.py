"""Path query operations: between-two-symbols path finding.

Mirrors the Rust ``paths.rs`` module.
"""

from __future__ import annotations

from typing import Any


def handle_paths(graph, params: dict[str, Any]) -> dict[str, Any]:
    """Find paths between two symbols using weighted path enumeration.

    Args:
        graph: The code graph.
        params: Parameters (from, to, max_hops, limit).

    Returns:
        Paths with costs and node lists.
    """
    from_id = _resolve(graph, params.get("from", ""))
    to_id = _resolve(graph, params.get("to", ""))

    if from_id is None or to_id is None:
        return {
            "operation": "paths",
            "paths": [],
            "error": "Both 'from' and 'to' must be valid qualified names",
        }

    max_hops = int(params.get("max_hops", 5))
    limit = int(params.get("limit", 10))

    from ....analysis.paths import PathQuery, find_top_paths
    paths = find_top_paths(graph, PathQuery(from_id=from_id, to_id=to_id, max_hops=max_hops), limit=limit)

    result_paths: list[dict[str, Any]] = []
    for path in paths:
        nodes = []
        for nid in path.nodes:
            node = graph.node(nid)
            if node:
                nodes.append({
                    "qualified_name": node.qualified_name,
                    "kind": str(node.kind),
                })
        result_paths.append({
            "cost": path.cost,
            "nodes": nodes,
        })

    return {
        "operation": "paths",
        "paths": result_paths,
    }


def _resolve(graph, target: str) -> Any | None:
    """Resolve a target string to a node ID."""
    nid = graph.find_by_qname(target) if hasattr(graph, "find_by_qname") else None
    if nid is not None:
        return nid
    try:
        from ....core.id import NodeId
        return NodeId(int(target))
    except (ValueError, TypeError):
        pass
    for node_id, node in graph.nodes():
        if node.qualified_name == target or node.name == target:
            return node_id
    return None
