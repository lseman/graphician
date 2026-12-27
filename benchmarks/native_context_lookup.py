"""Compare warm context lookup using the same graphician.db and different PYTHONPATHs."""
import argparse
import hashlib
import json
import resource
import statistics
import time
from pathlib import Path

from graphician.interfaces.cli.response import _minimal_context
from graphician.persistence.store import GraphStore


def benchmark(database, repeats):
    with GraphStore(database) as store:
        graph = store.load_graph()
        timings = {}
        for query in ("GraphicianMCP", "Graph.find_by_name", "how are function calls resolved",
                      "file::src/graphician/core/graph.py::Graph::find_by_name"):
            params = {"target": query}
            samples = []
            for i in range(repeats + 4):
                start = time.perf_counter_ns()
                result = _minimal_context(graph, params, store=store)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if not result.get("nodes"):
                    raise ValueError(f"missing results for {query}")
                if i >= 4:
                    samples.append(elapsed)
            timings[query] = round(statistics.median(samples), 4)
        digest = hashlib.sha256()
        cases = 0
        for query in timings:
            for mode in ("debug", "implement", "review"):
                for direction in ("in", "out", "both"):
                    for limit in (1, 5, 50):
                        for kinds in (None, ["calls"]):
                            params = dict(target=query, mode=mode, direction=direction, limit=limit,
                                          token_budget=1500, include_source=True, include_evidence=True)
                            if kinds:
                                params["edge_kinds"] = kinds
                            result = _minimal_context(graph, params, store=store)
                            digest.update(json.dumps(result, sort_keys=True).encode())
                            cases += 1
        return dict(nodes=graph.node_count(), edges=graph.edge_count(), repeats=repeats,
                    median_ms=timings, cases=cases, digest=digest.hexdigest(),
                    peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--repeats", type=int, default=40)
    args = parser.parse_args()
    print(json.dumps(benchmark(args.database, args.repeats)))
