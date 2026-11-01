"""Bridge Graphician's graph model to the optional Rust community engine.

Uses NativeGraph for zero-string-conversion community detection.
"""

from __future__ import annotations

from collections.abc import Callable

from ..._extract import (
    HAS_RUST,
    community_detection_infomap_from_native,
    community_detection_leiden_from_native,
    community_detection_louvain_from_native,
)
from ..._extract import (
    CommunityOptions as RustCommunityOptions,
)
from ...core.graph import Graph
from ...core.id import NodeId
from ..native import native_graph
from .core import CommunityOptions


def detect_native(
    graph: Graph,
    options: CommunityOptions,
    algorithm: str,
) -> dict[NodeId, int] | None:
    """Run a native algorithm, or return ``None`` when the extension is absent."""
    if not HAS_RUST or RustCommunityOptions is None:
        return None

    snapshot = native_graph(graph)
    if snapshot is None:
        return None
    if graph.node_count() == 0:
        return {}

    native_options = RustCommunityOptions(
        resolution=options.resolution,
        max_passes=options.max_passes,
        max_levels=options.max_levels,
        well_connectedness=options.well_connectedness,
        min_modularity_gain=options.min_modularity_gain,
    )

    # Dispatch to the native-from-native-graph function
    functions: dict[str, Callable[..., dict[int, int]] | None] = {
        "louvain": community_detection_louvain_from_native,
        "leiden": community_detection_leiden_from_native,
        "infomap": community_detection_infomap_from_native,
    }
    function = functions.get(algorithm)
    if function is None:
        return None

    labels = function(snapshot, native_options)
    return {NodeId(int(node_id)): int(label) for node_id, label in labels.items()}
