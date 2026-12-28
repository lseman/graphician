"""Path query operations: between-two-symbols path finding.

Mirrors the Rust ``paths.rs`` module.
"""

from __future__ import annotations

from typing import Any

from .parameters import resolve_target


def handle_paths(graph, params: dict[str, Any]) -> dict[str, Any]:
    """Find paths between two symbols using weighted path enumeration.

    Args:
        graph: The code graph.
        params: Parameters (from, to, max_hops, limit).

    Returns:
        Paths with costs and node lists.
    """
    from_id = resolve_target(graph, params.get("from", ""))
    to_id = resolve_target(graph, params.get("to", ""))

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
