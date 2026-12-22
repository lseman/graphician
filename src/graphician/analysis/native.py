"""Adapter from Graphician's Python graph to the required native snapshot."""

from __future__ import annotations

from .._extract import NativeGraph
from ..core.graph import Graph


def native_graph(graph: Graph):
    """Return the graph's persistent native snapshot for this graph generation.

    The snapshot is rebuilt after structural or edge kind/confidence mutations.
    Successive native algorithms share one indexed Rust graph while preserving
    Graphician's mutable Python interface.
    """
    if graph._native_snapshot is not None and graph._native_snapshot_key == graph._native_revision:
        return graph._native_snapshot

    edge_records = []
    confidence_scores = []
    for edge_id, source, target, edge in graph.edges():
        edge._watch_native_snapshot(graph, edge_id.value)
        edge_records.append((source.value, target.value, edge.kind.value, edge.confidence.value))
        confidence_scores.append(edge.score())
    snapshot = NativeGraph([node_id.value for node_id, _ in graph.nodes()], edge_records, confidence_scores)
    graph._native_snapshot = snapshot
    graph._native_snapshot_key = graph._native_revision
    return snapshot
