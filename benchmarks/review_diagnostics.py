"""Measure bridge deadlines and complete-result caching without counting errors as fast successes."""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from graphician.analysis.communities.bounded import bounded_communities
from graphician.analysis.communities.core import CommunityOptions
from graphician.analysis.communities.leiden import leiden_with_options
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.persistence.store import GraphStore


def sample():
    graph = Graph()
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, str(i))) for i in range(6)]
    for a, b in [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)]:
        graph.add_edge(ids[a], ids[b], Edge.extracted(EdgeKind.CALLS))
    return graph


def partition(labels):
    return sorted(sorted(n.value for n, group in labels.items() if group == value)
                  for value in set(labels.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    graph = sample()
    direct, cold, warm = [], [], []
    for _ in range(5):
        started = time.perf_counter()
        expected = leiden_with_options(graph, CommunityOptions())
        direct.append((time.perf_counter() - started) * 1000)
        graph._community_results.clear()
        started = time.perf_counter()
        labels, state = bounded_communities(graph)
        cold.append((time.perf_counter() - started) * 1000)
        assert state['analysis_state'] == 'complete' and partition(labels) == partition(expected)
        started = time.perf_counter()
        cached, state = bounded_communities(graph)
        warm.append((time.perf_counter() - started) * 1000)
        assert state['cache_hit'] and cached == labels
    with GraphStore(args.database) as store:
        large = store.load_graph()
    deadlines = []
    for budget in (100, 300, 500):
        started = time.perf_counter()
        labels, state = bounded_communities(large, timeout_ms=budget)
        deadlines.append({'budget_ms': budget, 'wall_ms': (time.perf_counter()-started)*1000,
                          'state': state, 'complete_partition': labels is not None})
    status = Path('/proc/self/status').read_text()
    peak = int(next(line.split()[1] for line in status.splitlines() if line.startswith('VmHWM:')))
    report = {'small_graph': {'nodes': graph.node_count(), 'edges': graph.edge_count(),
                              'direct_ms': direct, 'isolated_cold_ms': cold, 'cached_ms': warm,
                              'medians_ms': {'direct': statistics.median(direct),
                                             'isolated_cold': statistics.median(cold),
                                             'cached': statistics.median(warm)},
                              'partition_equivalence': True},
              'large_graph': {'database': str(args.database), 'nodes': large.node_count(),
                              'edges': large.edge_count(), 'deadlines': deadlines},
              'parent_peak_rss_kib': peak,
              'limitations': ['Parent RSS excludes the isolated worker',
                              'Native large-graph baseline was censored: interrupted at ~one minute without output',
                              'Timeouts are explicit failures, never successful latency samples',
                              'Small graph measures caching overhead, not representative large-graph acceleration']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['small_graph']['medians_ms']))


if __name__ == '__main__':
    main()
