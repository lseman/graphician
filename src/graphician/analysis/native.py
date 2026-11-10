"""Adapter from Graphician's Python graph to the optional native snapshot."""

from __future__ import annotations

from .._extract import HAS_RUST, NativeGraph
from ..core.graph import Graph

_unsupported_weighted_constructor: object | None = None


def _enum_value(value: object) -> str:
    """Accept both Graphician enums and their legacy string equivalents."""
    return str(getattr(value, "value", value))


def native_graph(graph: Graph):
    """Return the graph's persistent native snapshot when available.

    The snapshot is rebuilt after structural or edge kind/confidence mutations.
    Successive native algorithms share one indexed Rust graph while preserving
    Graphician's mutable Python interface.
    """
    global _unsupported_weighted_constructor
    if not HAS_RUST or NativeGraph is None or NativeGraph is _unsupported_weighted_constructor:
        return None
    if graph._native_snapshot is not None and graph._native_snapshot_key == graph._native_revision:
        return graph._native_snapshot

    edge_records = []
    confidence_scores = []
    for edge_id, source, target, edge in graph.edges():
        edge._watch_native_snapshot(graph, edge_id.value)
        edge_records.append((source.value, target.value, _enum_value(edge.kind), _enum_value(edge.confidence)))
        confidence_scores.append(edge.score())
    try:
        snapshot = NativeGraph([node_id.value for node_id, _ in graph.nodes()], edge_records, confidence_scores)
    except TypeError:
        # Older installed extensions lack weighted edges. Use the Python
        # algorithms instead of silently assigning every inference zero weight.
        _unsupported_weighted_constructor = NativeGraph
        return None
    graph._native_snapshot = snapshot
    graph._native_snapshot_key = graph._native_revision
    return snapshot
