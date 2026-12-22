"""Flow tracing and criticality scoring."""

from __future__ import annotations

from ...core.edge import EdgeKind
from ...core.id import NodeId
from ...core.node import Node
from .types import FlowOptions


def _trace_flow(
    graph,
    entry: NodeId,
    options: FlowOptions,
) -> list[tuple[NodeId, int]]:
    """Trace an entry through the required native flow engine."""
    from ..native import native_graph
    snapshot = native_graph(graph)
    placeholders = [nid.value for nid, node in graph.nodes() if node.qualified_name.startswith("call::")]
    members = snapshot.trace_flows([entry.value], placeholders, options.max_depth, options.max_nodes_per_flow)[0]
    return [(NodeId(nid), depth) for nid, depth in members]


def _compute_criticality(
    graph,
    members: list[tuple[NodeId, int]],
    entry_name: str,
    is_test_entry: bool,
) -> float:
    """Criticality score in [0, 1]. Higher = more important."""
    size = len(members)
    size_score = min(max(size * 0.1, 0.0), 0.6) if size > 1 else 0.0

    total_fanin = 0
    for nid, _ in members:
        total_fanin += sum(1 for _, e in graph.in_neighbors(nid) if e.kind == EdgeKind.CALLS)
    avg_fanin = total_fanin / size if size > 0 else 0.0
    reuse_score = min(avg_fanin / 8.0, 0.25)

    name = entry_name.lower()
    shape_bonus = 0.0
    if name in ("main", "__main__"):
        shape_bonus = 0.1
    elif name.startswith("handle") or name.startswith("on_") or name.startswith("serve"):
        shape_bonus = 0.05

    test_penalty = 0.2 if is_test_entry else 0.0

    return max(min(size_score + reuse_score + shape_bonus - test_penalty, 1.0), 0.0)


def _is_test_node(node: Node) -> bool:
    """Check if a node is a test node."""
    val = node.properties.get("is_test")
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.lower() in ("true", "1", "yes")
    return False
