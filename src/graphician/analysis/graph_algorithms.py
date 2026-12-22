"""Low-level graph algorithms for structural analysis.

Provides Tarjan's SCC, k-core decomposition, betweenness centrality,
articulation points, and NetworkX conversion utilities.

Structural kernels use the required native graph snapshot.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..core.graph import Graph
from ..core.id import NodeId

if TYPE_CHECKING:
    import networkx as nx


@dataclass
class Component:
    """A strongly connected component (cycle group)."""
    nodes: list[NodeId]


@dataclass
class CoreNumber:
    """K-core decomposition result for a node."""
    node: NodeId
    core: int


def cyclic_components(graph: Graph) -> list[Component]:
    """Find cyclic (strongly connected) components via Tarjan's algorithm.

    Returns only components with more than one node, or single-node
    self-loops. This is the structural-analysis version of find_cycles;
    it returns typed Component objects rather than dicts.
    """
    from .native import native_graph

    snapshot = native_graph(graph)
    return [
        Component(nodes=[NodeId(node_id) for node_id in component])
        for component in snapshot.cyclic_components()
    ]


def core_numbers(graph: Graph) -> dict[NodeId, int]:
    """K-core decomposition of the undirected view of the graph.

    Uses numba-accelerated algorithm when available, falling back to
    the pure-Python heap-based implementation.

    Returns a mapping from NodeId to its k-core number.
    """

    from .native import native_graph

    snapshot = native_graph(graph)
    return {
        NodeId(node_id): int(core)
        for node_id, core in snapshot.core_numbers().items()
    }


def approx_betweenness(graph: Graph, max_sources: int = 64) -> dict[NodeId, float]:
    """Approximate betweenness centrality via BFS from up to max_sources nodes.

    Uses the undirected view of the graph for shortest paths.
    """
    all_nodes = [nid.value for nid, _ in graph.nodes()]
    sources = all_nodes[:max_sources]
    node_to_idx = {node: i for i, node in enumerate(all_nodes)}
    adj_map: dict[int, set[int]] = defaultdict(set)
    for _, src, dst, _ in graph.edges():
        if src != dst:
            adj_map[node_to_idx[src.value]].add(node_to_idx[dst.value])
            adj_map[node_to_idx[dst.value]].add(node_to_idx[src.value])
    sources = all_nodes[:max_sources]
    scores: dict[NodeId, float] = defaultdict(float)

    for source in sources:
        # BFS from source
        queue = [source]
        pred: dict[int, list[int]] = defaultdict(list)
        dist: dict[int, int] = {source: 0}
        order: list[int] = []

        head = 0
        while head < len(queue):
            node = queue[head]
            head += 1
            order.append(node)
            next_dist = dist[node] + 1
            for neighbor in adj_map.get(node_to_idx.get(node, -1), set()):
                neighbor_node = all_nodes[neighbor]
                if neighbor_node not in dist:
                    dist[neighbor_node] = next_dist
                    queue.append(neighbor_node)
                if dist.get(neighbor_node) == next_dist:
                    pred[neighbor_node].append(node)

        # Dependency accumulation (reverse order)
        dependency: dict[int, float] = defaultdict(float)
        for node in reversed(order):
            coeff = (1.0 + dependency.get(node, 0.0)) / max(len(pred[node]), 1)
            for p in pred[node]:
                dependency[p] += coeff
            if node != source:
                scores[NodeId(node)] += dependency.get(node, 0.0)

    return dict(scores)


def _articulation_points(graph: Graph) -> list[int]:
    """Internal: articulation points on undirected view (returns node IDs).

    Uses numba-accelerated iterative algorithm when available.
    """

    from .native import native_graph

    snapshot = native_graph(graph)
    return list(snapshot.articulation_points())


def _to_nx(graph: Graph) -> nx.DiGraph:
    """Convert the code graph to NetworkX DiGraph."""
    import networkx as nx
    nx_graph = nx.DiGraph()
    for nid, node in graph.nodes():
        nx_graph.add_node(nid.value, **{
            "qualified_name": node.qualified_name,
            "kind": node.kind.value,
        })
    for _, src, dst, edge in graph.edges():
        nx_graph.add_edge(src.value, dst.value, **{
            "kind": edge.kind.value,
        })
    return nx_graph
