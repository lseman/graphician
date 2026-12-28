"""High-level analysis tools for structural analysis.

Provides cycle detection, god nodes, large functions, counterfactual analysis,
subgraph motif matching, and other high-level structural queries.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind
from .graph_algorithms import _to_nx

if TYPE_CHECKING:
    import networkx as nx


@dataclass
class HubNode:
    """A hub node — highest total degree (in + out), excluding File nodes."""
    node: NodeId
    name: str
    qualified_name: str
    kind: str
    file: str
    in_degree: int
    out_degree: int
    total_degree: int
    community_id: int | None = None


def find_cycles(
    graph: Graph,
    max_cycles: int = 50,
) -> dict[str, Any]:
    """Find dependency cycles via SCC (strongly connected components).

    SCCs with more than one node indicate cycles.
    """
    import networkx as nx
    nx_graph = _to_nx(graph)
    sccs = list(nx.strongly_connected_components(nx_graph))

    cycles: list[dict[str, Any]] = []
    for scc in sccs:
        if len(scc) < 2:
            continue

        # Extract cycle edges
        cycle_nodes = []
        for nid in scc:
            node = graph.node(NodeId(nid))
            if node:
                cycle_nodes.append({
                    "qualified_name": node.qualified_name,
                    "kind": node.kind.value,
                })

        # Find edges within the SCC
        cycle_edges = []
        for src, dst, data in nx_graph.subgraph(scc).edges(data=True):
            src_node = graph.node(NodeId(src))
            dst_node = graph.node(NodeId(dst))
            if src_node and dst_node:
                cycle_edges.append({
                    "source": src_node.qualified_name,
                    "target": dst_node.qualified_name,
                    "kind": data.get("kind", "unknown"),
                })

        cycles.append({
            "size": len(scc),
            "nodes": cycle_nodes[:20],
            "edges": cycle_edges[:30],
        })

    cycles.sort(key=lambda c: c["size"], reverse=True)
    return {
        "cycles": cycles[:max_cycles],
        "total": len(cycles),
    }


def find_articulation_points(
    graph: Graph,
) -> dict[str, Any]:
    """Find articulation points (cut vertices in undirected view)."""
    import networkx as nx
    nx_graph = _to_nx(graph)
    ug = nx_graph.to_undirected()
    points = nx.articulation_points(ug)

    result: list[dict[str, Any]] = []
    for nid in points:
        node = graph.node(NodeId(nid))
        if node:
            result.append({
                "qualified_name": node.qualified_name,
                "kind": node.kind.value,
                "name": node.name,
            })

    return {"articulation_points": result, "total": len(result)}


def find_god_nodes(
    graph: Graph,
    top: int = 20,
    *,
    seed: NodeId | None = None,
) -> dict[str, Any]:
    """Top nodes by PageRank, filtered to exclude synthetic noise."""
    from .centrality import is_rank_noise, pagerank, personalized_pagerank

    scores = pagerank(graph) if seed is None else personalized_pagerank(graph, [(seed, 1.0)])

    gods: list[dict[str, Any]] = []
    for nid, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        if len(gods) >= top:
            break
        node = graph.node(nid)
        if node and not is_rank_noise(node):
            gods.append({
                "qualified_name": node.qualified_name,
                "kind": node.kind.value,
                "pagerank": round(score, 6),
            })

    return {"god_nodes": gods, "total": len(gods)}


def find_large_functions(
    graph: Graph,
    min_lines: int = 30,
) -> dict[str, Any]:
    """Find functions exceeding a line threshold."""
    large: list[dict[str, Any]] = []
    for _nid, node in graph.nodes():
        if node.kind in (NodeKind.FUNCTION, NodeKind.METHOD):
            lines = node.properties.get("line_count")
            if lines is None and node.line_start is not None and node.line_end is not None:
                lines = node.line_end - node.line_start
            if isinstance(lines, (int, float)) and lines >= min_lines:
                large.append({
                    "qualified_name": node.qualified_name,
                    "kind": node.kind.value,
                    "name": node.name,
                    "line_count": lines,
                    "source_uri": node.source_uri,
                })

    large.sort(key=lambda x: x["line_count"], reverse=True)
    return {"large_functions": large, "total": len(large)}


def find_counterfactual(
    graph: Graph,
    target_qname: str,
    *,
    direction: str = "both",
    max_depth: int = 5,
) -> dict[str, Any]:
    """Report incident links and neighbors lost in a bounded directional walk."""
    from .utilities import _qname_or_placeholder

    target_id = graph.find_by_qname(target_qname)
    if target_id is None:
        return {"error": f"Node not found: {target_qname}"}

    node = graph.node(target_id)
    if node is None:
        return {"error": f"Node not found: {target_qname}"}

    if direction not in {"in", "out", "both"} or max_depth < 0:
        raise ValueError("Invalid counterfactual direction or depth")
    neighbors = []
    if direction in ("in", "both"):
        neighbors.append(graph.in_neighbors)
    if direction in ("out", "both"):
        neighbors.append(graph.out_neighbors)

    # Dropping every first-hop link disconnects the entire reachable set.
    seen = {target_id}
    frontier = {target_id}
    for _ in range(max_depth):
        frontier = {
            peer for current in frontier for adjacent in neighbors
            for peer, _edge in adjacent(current) if peer not in seen
        }
        if not frontier:
            break
        seen.update(frontier)
    affected = sorted(peer.value for peer in seen if peer != target_id)
    broken_incoming = [
        {"source": _qname_or_placeholder(graph, src.value), "edge_kind": edge.kind.value}
        for src, edge in graph.in_neighbors(target_id)
    ] if direction in ("in", "both") else []
    broken_outgoing = [
        {"target": _qname_or_placeholder(graph, dst.value), "edge_kind": edge.kind.value}
        for dst, edge in graph.out_neighbors(target_id)
    ] if direction in ("out", "both") else []

    return {
        "target": target_qname,
        "node_kind": node.kind.value,
        "affected_node_count": len(affected),
        "affected_nodes": [
            _qname_or_placeholder(graph, nid)
            for nid in affected[:50]
        ],
        "broken_incoming_edges": broken_incoming,
        "broken_outgoing_edges": broken_outgoing,
    }


def find_motifs(
    graph: Graph,
    pattern: str = "diamond",
) -> dict[str, Any]:
    """Subgraph motif matching.

    Patterns:
    - diamond: A→B, A→C, B→D, C→D (diamond inheritance)
    - feedback: A→B→A (mutual dependency)
    - fan_in: Multiple sources to one target
    - fan_out: One source to multiple targets
    """
    nx_graph = _to_nx(graph)

    if pattern == "diamond":
        return _find_diamonds(nx_graph, graph)
    elif pattern == "feedback":
        return _find_feedback(nx_graph, graph)
    elif pattern == "fan_in":
        return _find_fan_in(nx_graph, graph, threshold=3)
    elif pattern == "fan_out":
        return _find_fan_out(nx_graph, graph, threshold=3)
    else:
        return {"error": f"Unknown pattern: {pattern}"}


def _find_diamonds(nx_graph: nx.DiGraph, graph: Graph) -> dict[str, Any]:
    """Find diamond patterns: A→B, A→C, B→D, C→D."""
    from .utilities import _qname_or_placeholder

    diamonds: list[dict[str, Any]] = []

    for a in nx_graph.nodes():
        successors_a = list(nx_graph.successors(a))
        if len(successors_a) < 2:
            continue

        for i in range(len(successors_a)):
            for j in range(i + 1, len(successors_a)):
                b, c = successors_a[i], successors_a[j]
                # Find common successors of b and c
                successors_b = set(nx_graph.successors(b))
                successors_c = set(nx_graph.successors(c))
                common = successors_b & successors_c

                for d in common:
                    if d == a:
                        continue
                    nodes = [
                        _qname_or_placeholder(graph, n)
                        for n in [a, b, c, d]
                    ]
                    diamonds.append({
                        "pattern": "diamond",
                        "nodes": nodes,
                        "edges": [
                            f"{nodes[0]}→{nodes[1]}",
                            f"{nodes[0]}→{nodes[2]}",
                            f"{nodes[1]}→{nodes[3]}",
                            f"{nodes[2]}→{nodes[3]}",
                        ],
                    })

    return {"motifs": diamonds[:50], "pattern": "diamond", "total": len(diamonds)}


def _find_feedback(nx_graph: nx.DiGraph, graph: Graph) -> dict[str, Any]:
    """Find feedback loops: A→B→A."""
    from .utilities import _qname_or_placeholder

    feedback: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()

    for a, b in nx_graph.edges():
        if b in nx_graph.successors(a) and (b, a) in nx_graph.edges():
            pair = tuple(sorted([a, b]))
            if pair not in seen:
                seen.add(pair)
                nodes = [_qname_or_placeholder(graph, n) for n in [a, b]]
                feedback.append({
                    "pattern": "feedback",
                    "nodes": nodes,
                    "edges": [f"{nodes[0]}→{nodes[1]}", f"{nodes[1]}→{nodes[0]}"],
                })

    return {"motifs": feedback[:50], "pattern": "feedback", "total": len(feedback)}


def _find_fan_in(nx_graph: nx.DiGraph, graph: Graph, threshold: int = 3) -> dict[str, Any]:
    """Find nodes with many incoming edges (fan-in)."""
    fan_in: list[dict[str, Any]] = []
    for nid in nx_graph.nodes():
        in_degree = nx_graph.in_degree(nid)
        if in_degree >= threshold:
            node = graph.node(NodeId(nid))
            if node:
                fan_in.append({
                    "pattern": "fan_in",
                    "qualified_name": node.qualified_name,
                    "kind": node.kind.value,
                    "in_degree": in_degree,
                })

    fan_in.sort(key=lambda x: x["in_degree"], reverse=True)
    return {"motifs": fan_in[:50], "pattern": "fan_in", "total": len(fan_in)}


def _find_fan_out(nx_graph: nx.DiGraph, graph: Graph, threshold: int = 3) -> dict[str, Any]:
    """Find nodes with many outgoing edges (fan-out)."""
    fan_out: list[dict[str, Any]] = []
    for nid in nx_graph.nodes():
        out_degree = nx_graph.out_degree(nid)
        if out_degree >= threshold:
            node = graph.node(NodeId(nid))
            if node:
                fan_out.append({
                    "pattern": "fan_out",
                    "qualified_name": node.qualified_name,
                    "kind": node.kind.value,
                    "out_degree": out_degree,
                })

    fan_out.sort(key=lambda x: x["out_degree"], reverse=True)
    return {"motifs": fan_out[:50], "pattern": "fan_out", "total": len(fan_out)}
