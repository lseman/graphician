"""Community quality metrics and cohesion analysis."""

from __future__ import annotations

from dataclasses import dataclass

from ..native import native_graph

LOW_COHESION_THRESHOLD = 0.15


@dataclass
class CommunityQuality:
    """Aggregate quality metrics for a community partition."""
    community_count: int = 0
    singleton_count: int = 0
    min_size: int = 0
    max_size: int = 0
    mean_size: float = 0.0
    score: float = 0.0
    disconnected_communities: int = 0
    mean_conductance: float = 0.0
    max_conductance: float = 0.0
    mean_cohesion: float = 0.0
    low_cohesion_communities: int = 0


def community_cohesion(
    graph,
    communities: dict[int, int],
) -> dict[int, float]:
    """Compute cohesion for each community.

    Cohesion = actual internal edges / possible internal edges.
    A community with n nodes has n*(n-1)/2 possible directed edges.
    Returns {community_id: cohesion_score}.
    """
    snapshot = native_graph(graph)
    metrics = snapshot.community_quality_metrics(list(communities.items()))
    return metrics[0]


def community_quality(
    graph,
    communities: dict[int, int],
    resolution: float = 1.0,
) -> CommunityQuality:
    """Compute aggregate quality metrics for a community partition.

    Args:
        graph: The graph to analyze.
        communities: Mapping from node_id -> community_id.
        resolution: Resolution parameter for the quality score.

    Returns:
        CommunityQuality with aggregate metrics.
    """
    snapshot = native_graph(graph)
    metrics = snapshot.community_quality_metrics(list(communities.items()), resolution)
    return CommunityQuality(
        community_count=metrics[1],
        singleton_count=metrics[2],
        min_size=metrics[3],
        max_size=metrics[4],
        mean_size=round(metrics[5], 2),
        score=round(metrics[6], 4),
        disconnected_communities=0,
        mean_conductance=round(metrics[7], 4),
        max_conductance=round(metrics[8], 4),
        mean_cohesion=round(metrics[9], 4),
        low_cohesion_communities=metrics[10],
    )
