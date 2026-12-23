"""Time native top-path search at its hop boundary on a high-fanout graph.

Graph construction is excluded. An unreachable target forces traversal rather
than early result selection. This isolates boundary overhead, not full builds.
"""

import argparse
import json
import platform
import statistics
import time
from pathlib import Path

from graphician._extract import NativeGraph
from graphician.analysis.paths import PathQuery
from graphician.core import NodeId


def benchmark(fanout, repetitions):
    graph = NativeGraph(list(range(fanout + 2)),
                        [(0, node, "calls", "extracted", 1.0) for node in range(1, fanout + 1)])
    results = {}
    for hops in (0, 1):
        query = PathQuery(NodeId(0), NodeId(fanout + 1), max_hops=hops)
        samples = []
        for _ in range(repetitions):
            started = time.perf_counter()
            paths = graph.top_paths(query)
            samples.append(time.perf_counter() - started)
            assert paths == []
        results[str(hops)] = {"seconds": samples, "median_seconds": statistics.median(samples)}
    return {"python": platform.python_version(), "fanout": fanout,
            "repetitions": repetitions, "max_hops": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fanout", type=int, default=50_000)
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = benchmark(args.fanout, args.repetitions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
