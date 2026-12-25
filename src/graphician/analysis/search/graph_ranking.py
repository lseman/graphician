"""Bounded personalized PageRank for source-context candidates."""

from collections import defaultdict, deque
from typing import Any

from ...core import EdgeKind, NodeId


def rerank(graph, hits, weight):
    """Diffuse the top five callable seeds over the candidates' induced call graph."""
    if not hits or weight == 0:
        return hits
    nodes = {hit["id"] for hit in hits}
    adjacency: dict[int, set[int]] = {node: set() for node in nodes}
    for node in sorted(nodes):
        for target, edge in graph.out_neighbors(NodeId(node)):
            if (edge.kind is EdgeKind.CALLS and edge.confidence.value != "ambiguous"
                    and target.value in nodes and target.value != node):
                adjacency[node].add(target.value)
                adjacency[target.value].add(node)
    seed_ids = [hit["id"] for hit in hits if hit["kind"] in {"function", "method"}][:5]
    if not seed_ids:
        return hits
    restart = {node: (1 / len(seed_ids) if node in seed_ids else 0.0) for node in nodes}
    probability = dict(restart)
    for _ in range(30):
        sinks = sum(probability[node] for node, neighbors in adjacency.items() if not neighbors)
        updated = {node: (0.15 + 0.85 * sinks) * restart[node] for node in nodes}
        for node, neighbors in adjacency.items():
            if neighbors:
                for target in sorted(neighbors):
                    updated[target] += 0.85 * probability[node] / len(neighbors)
        probability = updated
    maximum = max(probability.values())
    positions = {hit["id"]: rank for rank, hit in enumerate(hits)}
    return sorted(hits, key=lambda hit: (
        -int(hit["score"]),
        -((1 - weight) * 61 / (61 + positions[hit["id"]])
          + weight * probability[hit["id"]] / maximum),
        positions[hit["id"]],
    ))


def preserve_file_slots(original, reranked):
    """Reorder symbols only within each source file's original result slots."""
    queues: defaultdict[str | None, deque[dict[str, Any]]] = defaultdict(deque)
    for hit in reranked:
        queues[hit["source_uri"]].append(hit)
    return [queues[hit["source_uri"]].popleft() for hit in original]
