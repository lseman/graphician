"""Shared utilities for communities module."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...core.graph import Graph
from ...core.id import NodeId

if TYPE_CHECKING:
    import networkx as nx


def _node_summary(graph: Graph, node_id: int) -> dict[str, Any]:
    """Build a compact {qualified_name, kind} summary for a node id.

    Falls back to a placeholder if the node is missing from the graph.
    """
    node = graph.node(NodeId(node_id))
    if node is None:
        return {"qualified_name": f"node:{node_id}", "kind": "unknown"}
    return {"qualified_name": node.qualified_name, "kind": node.kind.value}


def _qualified_name_or_fallback(graph: Graph, node_id: NodeId) -> str:
    """Resolve a node's qualified name, or a `node:<id>` placeholder if missing."""
    node = graph.node(node_id)
    return node.qualified_name if node is not None else f"node:{node_id.value}"


def _find_community(node_id: int, communities: dict[int, set[int]]) -> int:
    """Find which community a node belongs to."""
    for cid, nodes in communities.items():
        if node_id in nodes:
            return cid
    return -1


def _to_networkx(graph: Graph) -> nx.DiGraph:
    """Convert the code graph to NetworkX DiGraph."""
    import networkx as nx
    nx_graph = nx.DiGraph()

    for nid, node in graph.nodes():
        nx_graph.add_node(nid.value, **{
            "qualified_name": node.qualified_name,
            "kind": node.kind.value,
            "name": node.name,
        })

    for _, src, dst, edge in graph.edges():
        nx_graph.add_edge(src.value, dst.value, **{
            "kind": edge.kind.value,
            "confidence": edge.confidence.value,
        })

    return nx_graph


def _undirected_graph(graph: Graph) -> nx.Graph:
    """Build only the topology used by unweighted community metrics."""
    import networkx as nx

    topology = nx.Graph()
    topology.add_nodes_from(nid.value for nid, _ in graph.nodes())
    topology.add_edges_from((src, dst) for _, src, dst, _ in graph.edge_records())
    return topology


def _community_report(
    graph: Graph, algorithm: str, assignments: dict[NodeId, int],
) -> dict[str, Any]:
    """Summarize a complete partition, limiting only the displayed samples."""
    from collections import defaultdict

    import networkx as nx

    groups: dict[int, set[int]] = defaultdict(set)
    for nid, cid in assignments.items():
        groups[cid].add(nid.value)

    topology = _undirected_graph(graph)
    quality = 0.0
    if topology.number_of_edges():
        quality = nx.algorithms.community.modularity(topology, groups.values())

    cross: list[dict[str, Any]] = []
    for _, src, dst, edge in graph.edges():
        src_comm = assignments[src]
        dst_comm = assignments[dst]
        if src_comm != dst_comm:
            cross.append({
                "source": _qualified_name_or_fallback(graph, src),
                "target": _qualified_name_or_fallback(graph, dst),
                "kind": edge.kind.value,
                "from_community": src_comm,
                "to_community": dst_comm,
            })
            if len(cross) == 50:
                break

    return {
        "algorithm": algorithm,
        "quality": quality,
        "community_count": len(groups),
        "communities": [
            {
                "id": cid,
                "size": len(nodes),
                "nodes": [_node_summary(graph, nid) for nid in sorted(nodes)[:20]],
            }
            for cid, nodes in sorted(groups.items())
        ],
        "cross_community_edges": cross,
    }
