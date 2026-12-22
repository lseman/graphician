"""Shared infrastructure for community detection algorithms.

Mirrors the Rust ``mod.rs`` module: WorkingGraph, CommunityOptions,
edge kind weights, graph aggregation, connectivity enforcement,
and relabeling helpers.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...core.edge import EdgeKind

# ── Options ──────────────────────────────────────────────────────────


@dataclass
class CommunityOptions:
    """Options for community detection algorithms.

    Mirrors Rust ``CommunityOptions`` (mod.rs:14-24).
    """

    resolution: float = 1.0
    max_passes: int = 50
    max_levels: int = 10
    well_connectedness: float = 1.0
    min_modularity_gain: float = 1e-7


# ── Edge kind weights ────────────────────────────────────────────────


def edge_kind_weight(kind: EdgeKind) -> float:
    """Weight for an edge kind in community detection.

    Mirrors Rust ``edge_kind_weight`` (mod.rs:195-207).
    Ambiguous edges get weight 0.15 (handled in WorkingGraph).
    """
    return {
        EdgeKind.INHERITS: 1.25,
        EdgeKind.IMPLEMENTS: 1.25,
        EdgeKind.DEFINES: 0.7,
        EdgeKind.CALLS: 0.55,
        EdgeKind.DATA_FLOW: 0.65,
        EdgeKind.READS_WRITES: 0.85,
        EdgeKind.MENTIONS: 0.75,
        EdgeKind.DESCRIBES: 0.75,
        EdgeKind.DOCUMENTED_BY: 0.75,
        EdgeKind.TESTED_BY: 0.6,
        EdgeKind.IMPORTS: 0.45,
        EdgeKind.DEPENDS_ON: 0.45,
        EdgeKind.SIMILAR_TO: 0.55,
        EdgeKind.RATIONALE_FOR: 0.55,
        EdgeKind.ILLUSTRATES: 0.55,
        EdgeKind.MEMBER_OF: 0.1,
        EdgeKind.ENTRY_OF: 0.1,
    }.get(kind, 0.55)
