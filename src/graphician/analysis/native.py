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

    snapshot = NativeGraph.from_graph(graph)
    graph._native_snapshot = snapshot
    graph._native_snapshot_key = graph._native_revision
    return snapshot
