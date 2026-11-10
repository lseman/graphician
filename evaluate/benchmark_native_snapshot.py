"""Measure automatic edge invalidation against the former snapshot-cache policy.

Graph construction is excluded. Cold construction and cached access are timed
separately; Python-only allocation peaks are sampled outside timing runs.
The legacy policy is a cost baseline and intentionally stays stale after a
confidence mutation. It is not a correctness-equivalent alternative.
"""

import argparse
import json
import platform
import statistics
import time
import tracemalloc
from itertools import pairwise

from graphician._extract import HAS_RUST, NativeGraph
from graphician.analysis.native import native_graph
from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind


def legacy_snapshot(graph):
    if graph._native_snapshot is not None and graph._native_snapshot_key == graph._native_revision:
        return graph._native_snapshot
    snapshot = NativeGraph([nid.value for nid, _ in graph.nodes()],
                           [(src.value, dst.value, edge.kind.value, edge.confidence.value)
                            for _, src, dst, edge in graph.edges()])
    graph._native_snapshot = snapshot
    graph._native_snapshot_key = graph._native_revision
    return snapshot


def fixture(edge_count):
    graph = Graph()
    nodes = [graph.add_node(Node.new(NodeKind.FUNCTION, f"f{index}")) for index in range(edge_count + 1)]
    first_edge = None
    for source, target in pairwise(nodes):
        edge = Edge.extracted(EdgeKind.CALLS)
        graph.add_edge(source, target, edge)
        if first_edge is None:
            first_edge = edge
    return graph, first_edge


def benchmark(edges, repetitions, cached_calls):
    samples = {name: {"cold_seconds": [], "cached_seconds": []} for name in ("legacy", "automatic")}
    strategies = {"legacy": legacy_snapshot, "automatic": native_graph}
    for repetition in range(repetitions):
        for name in (["legacy", "automatic"] if repetition % 2 == 0 else ["automatic", "legacy"]):
            graph, edge = fixture(edges)
            lookup = strategies[name]
            started = time.perf_counter()
            first = lookup(graph)
            samples[name]["cold_seconds"].append(time.perf_counter() - started)
            started = time.perf_counter()
            for _ in range(cached_calls):
                assert lookup(graph) is first
            samples[name]["cached_seconds"].append(time.perf_counter() - started)
            edge.confidence = Confidence.AMBIGUOUS
            refreshed = lookup(graph) is not first
            assert refreshed == (name == "automatic")
    for name, lookup in strategies.items():
        graph, _ = fixture(edges)
        tracemalloc.start()
        lookup(graph)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        samples[name]["python_peak_allocated_bytes"] = peak
        samples[name]["median_cold_seconds"] = statistics.median(samples[name]["cold_seconds"])
        samples[name]["median_cached_seconds"] = statistics.median(samples[name]["cached_seconds"])
    return {"python": platform.python_version(), "edges": edges, "repetitions": repetitions,
            "cached_calls_per_sample": cached_calls,
            "memory_scope": "Python allocations during cold snapshot creation; native Rust allocations excluded",
            "legacy_is_stale_after_edge_mutation": True, "strategies": samples}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edges", type=int, default=5000)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--cached-calls", type=int, default=20000)
    args = parser.parse_args()
    if not HAS_RUST or NativeGraph is None:
        parser.error("native graph extension is required")
    if min(args.edges, args.repetitions, args.cached_calls) < 1:
        parser.error("all dimensions must be positive")
    print(json.dumps(benchmark(args.edges, args.repetitions, args.cached_calls), indent=2))
