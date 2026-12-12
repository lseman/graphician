"""Low-level graph algorithms for structural analysis.

Provides Tarjan's SCC, k-core decomposition, betweenness centrality,
articulation points, and NetworkX conversion utilities.

Optimized versions use numpy/numba for performance-critical paths.
"""

from __future__ import annotations

import heapq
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
    if snapshot is not None:
        return [
            Component(nodes=[NodeId(node_id) for node_id in component])
            for component in snapshot.cyclic_components()
        ]

    # Tarjan's SCC
    index_counter = [0]
    stack: list[NodeId] = []
    on_stack: set[NodeId] = set()
    indices: dict[NodeId, int] = {}
    lowlinks: dict[NodeId, int] = {}
    components: list[list[NodeId]] = []
    adjacency: dict[NodeId, list[NodeId]] = defaultdict(list)
    self_loop_nodes: set[NodeId] = set()
    for _, source, target, _edge in graph.edges():
        adjacency[source].append(target)
        if source == target:
            self_loop_nodes.add(source)

    def strong_connect(v: NodeId) -> None:
        indices[v] = index_counter[0]
        lowlinks[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for neighbor in adjacency.get(v, []):
            if neighbor not in indices:
                strong_connect(neighbor)
                lowlinks[v] = min(lowlinks[v], lowlinks[neighbor])
            elif neighbor in on_stack:
                lowlinks[v] = min(lowlinks[v], indices[neighbor])

        if lowlinks[v] == indices[v]:
            component: list[NodeId] = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                component.append(w)
                if w == v:
                    break
            components.append(component)

    for nid, _ in graph.nodes():
        if nid not in indices:
            strong_connect(nid)

    # Filter to only cyclic components (size > 1 or self-loop)
    return [
        Component(nodes=c)
        for c in components
        if len(c) > 1 or (len(c) == 1 and c[0] in self_loop_nodes)
    ]


def core_numbers(graph: Graph) -> dict[NodeId, int]:
    """K-core decomposition of the undirected view of the graph.

    Uses numba-accelerated algorithm when available, falling back to
    the pure-Python heap-based implementation.

    Returns a mapping from NodeId to its k-core number.
    """
    import numpy as np

    from .native import native_graph

    snapshot = native_graph(graph)
    if snapshot is not None:
        return {
            NodeId(node_id): int(core)
            for node_id, core in snapshot.core_numbers().items()
        }

    # Build undirected adjacency as CSR
    edge_set: set[tuple[int, int]] = set()
    for _, src, dst, _edge in graph.edges():
        if src != dst:
            edge_set.add((min(src.value, dst.value), max(src.value, dst.value)))

    all_nodes: list[int] = [nid.value for nid, _ in graph.nodes()]
    n = len(all_nodes)
    node_to_idx: dict[int, int] = {v: i for i, v in enumerate(all_nodes)}

    adj_map: dict[int, set[int]] = defaultdict(set)
    for u, v in edge_set:
        u_idx = node_to_idx.get(u)
        v_idx = node_to_idx.get(v)
        if u_idx is not None and v_idx is not None:
            adj_map[u_idx].add(v_idx)
            adj_map[v_idx].add(u_idx)

    # Build CSR arrays
    nnz = sum(len(v) for v in adj_map.values())
    row_ptr = np.zeros(n + 1, dtype=np.intp)
    col_idx = np.zeros(nnz, dtype=np.intp)

    for i in range(n):
        row_ptr[i + 1] = row_ptr[i] + len(adj_map.get(i, set()))

    for i in range(n):
        start = row_ptr[i]
        for j, v in enumerate(sorted(adj_map.get(i, set()))):
            col_idx[start + j] = v

    # Use numba-accelerated k-core if available
    if _has_numba_algs():
        from .numba_graph_algs import kcore_csr
        cores = kcore_csr(row_ptr, col_idx)
        return {NodeId(all_nodes[i]): int(cores[i]) for i in range(n)}

    # Fallback: pure Python heap-based
    remaining: set[int] = set(range(n))
    degree: dict[int, int] = {i: len(adj_map.get(i, set())) for i in range(n)}
    core_map: dict[NodeId, int] = {}
    current_core = 0
    heap = [(d, i) for i, d in degree.items()]
    heapq.heapify(heap)

    while heap:
        min_degree, node = heapq.heappop(heap)
        if node not in remaining or min_degree != degree.get(node, 0):
            continue
        current_core = max(current_core, min_degree)
        core_map[NodeId(all_nodes[node])] = current_core
        remaining.discard(node)

        for neighbor in adj_map.get(node, set()):
            if neighbor in remaining:
                degree[neighbor] = max(0, degree[neighbor] - 1)
                heapq.heappush(heap, (degree[neighbor], neighbor))

    return core_map


def approx_betweenness(graph: Graph, max_sources: int = 64) -> dict[NodeId, float]:
    """Approximate betweenness centrality via BFS from up to max_sources nodes.

    Uses the undirected view of the graph for shortest paths.
    Uses numba-accelerated implementation when available.
    """
    import numpy as np
    # Build undirected adjacency as CSR
    edge_set: set[tuple[int, int]] = set()
    for _, src, dst, _edge in graph.edges():
        if src != dst:
            edge_set.add((min(src.value, dst.value), max(src.value, dst.value)))

    all_nodes: list[int] = [nid.value for nid, _ in graph.nodes()]
    n = len(all_nodes)
    node_to_idx: dict[int, int] = {v: i for i, v in enumerate(all_nodes)}

    adj_map: dict[int, set[int]] = defaultdict(set)
    for u, v in edge_set:
        u_idx = node_to_idx.get(u)
        v_idx = node_to_idx.get(v)
        if u_idx is not None and v_idx is not None:
            adj_map[u_idx].add(v_idx)
            adj_map[v_idx].add(u_idx)

    # Build CSR arrays
    nnz = sum(len(v) for v in adj_map.values())
    row_ptr = np.zeros(n + 1, dtype=np.intp)
    col_idx = np.zeros(nnz, dtype=np.intp)

    for i in range(n):
        row_ptr[i + 1] = row_ptr[i] + len(adj_map.get(i, set()))

    for i in range(n):
        start = row_ptr[i]
        for j, v in enumerate(sorted(adj_map.get(i, set()))):
            col_idx[start + j] = v

    sources = all_nodes[:max_sources]
    source_indices = np.array([node_to_idx[s] for s in sources if s in node_to_idx], dtype=np.intp)

    # Use numba-accelerated betweenness if available
    if _has_numba_algs():
        from .numba_graph_algs import betweenness_approx_csr
        scores_arr = betweenness_approx_csr(row_ptr, col_idx, source_indices, max_sources)
        return {NodeId(all_nodes[i]): float(scores_arr[i]) for i in range(n)}

    # Fallback: pure Python BFS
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
    import numpy as np

    from .native import native_graph

    snapshot = native_graph(graph)
    if snapshot is not None:
        return list(snapshot.articulation_points())

    # Build undirected adjacency as CSR
    edge_set: set[tuple[int, int]] = set()
    for _, src, dst, _edge in graph.edges():
        if src != dst:
            edge_set.add((min(src.value, dst.value), max(src.value, dst.value)))

    all_nodes: list[int] = [nid.value for nid, _ in graph.nodes()]
    n = len(all_nodes)
    node_to_idx: dict[int, int] = {v: i for i, v in enumerate(all_nodes)}

    adj_map: dict[int, set[int]] = defaultdict(set)
    for u, v in edge_set:
        u_idx = node_to_idx.get(u)
        v_idx = node_to_idx.get(v)
        if u_idx is not None and v_idx is not None:
            adj_map[u_idx].add(v_idx)
            adj_map[v_idx].add(u_idx)

    # Build CSR arrays
    nnz = sum(len(v) for v in adj_map.values())
    row_ptr = np.zeros(n + 1, dtype=np.intp)
    col_idx = np.zeros(nnz, dtype=np.intp)

    for i in range(n):
        row_ptr[i + 1] = row_ptr[i] + len(adj_map.get(i, set()))

    for i in range(n):
        start = row_ptr[i]
        for j, v in enumerate(sorted(adj_map.get(i, set()))):
            col_idx[start + j] = v

    # Use numba-accelerated articulation points if available
    if _has_numba_algs():
        from .numba_graph_algs import articulation_points_csr
        is_art = articulation_points_csr(row_ptr, col_idx)
        return [all_nodes[i] for i in range(n) if is_art[i]]

    # Fallback: iterative DFS (avoiding recursion limit)
    adj: dict[int, set[int]] = defaultdict(set)
    for _, src, dst, _edge in graph.edges():
        if src != dst:
            adj[src.value].add(dst.value)
            adj[dst.value].add(src.value)

    visited: set[int] = set()
    discovery: dict[int, int] = {}
    low: dict[int, int] = {}
    time_counter = [0]
    points: set[int] = set()

    # Iterative DFS with explicit stack
    for nid, _ in graph.nodes():
        nid_val = nid.value
        if nid_val in visited:
            continue

        # Stack entries: (node, parent, neighbor_index, children_count)
        stack: list[tuple[int, int | None, int, int]] = [(nid_val, None, 0, 0)]
        child_count: dict[int, int] = {nid_val: 0}

        while stack:
            node, parent, nidx, _ = stack[-1]

            if node not in visited:
                visited.add(node)
                discovery[node] = time_counter[0]
                low[node] = time_counter[0]
                time_counter[0] += 1

            neighbors = adj.get(node, set())
            neighbor_list = list(neighbors)

            if nidx < len(neighbor_list):
                # Update stack with next neighbor
                stack[-1] = (node, parent, nidx + 1, child_count.get(node, 0))
                neighbor = neighbor_list[nidx]

                if neighbor == parent:
                    continue

                if neighbor not in visited:
                    child_count[node] = child_count.get(node, 0) + 1
                    stack.append((neighbor, node, 0, 0))
                else:
                    # Back edge
                    low[node] = min(low[node], discovery[neighbor])
            else:
                # All neighbors processed, pop stack
                stack.pop()

                # Update parent's low value
                if parent is not None:
                    low[parent] = min(low[parent], low[node])

                    # Check articulation point condition
                    if low[node] >= discovery[parent]:
                        child_count[parent] = child_count.get(parent, 0) + 1
                        if (parent != nid_val and child_count[parent] > 1) or (parent == nid_val and child_count[parent] > 1):
                            points.add(parent)

    return list(points)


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


def _has_numba_algs() -> bool:
    """Check if numba-accelerated algorithms are available."""
    from .numba_graph_algs import has_numba as has_numba_algs
    return has_numba_algs()
