"""Measure warm hybrid ranking and verify both tiered and final results."""
import argparse
import hashlib
import json
import statistics
from pathlib import Path
from time import perf_counter_ns

from semantic_candidates import QUERIES

import graphician
from graphician.analysis.search import hybrid_search
from graphician.analysis.search.trigram_index import task_candidate_scores
from graphician.persistence.store import GraphStore

GROUPS = {
    "questions": QUERIES,
    "identifiers": ("GraphicianMCP", "search", "minimal_context", "Graph.find_by_name", "hybrid", "node"),
}


def benchmark(database, repeats):
    digest = hashlib.sha256()
    times = {}
    with GraphStore(database) as store:
        graph = store.load_graph()
        for group, queries in GROUPS.items():
            for query in queries:
                for semantic in (True, False):
                    label = group + ("_semantic" if semantic else "_lexical")
                    samples = times.setdefault(label, [])
                    expected = hybrid_search(graph, query, limit=50, store=store, use_semantic=semantic)
                    digest.update(json.dumps(expected, sort_keys=True).encode())
                    for _ in range(repeats):
                        start = perf_counter_ns()
                        result = hybrid_search(graph, query, limit=50, store=store, use_semantic=semantic)
                        samples.append((perf_counter_ns() - start) / 1e6)
                        if result != expected:
                            raise ValueError(f"unstable ordering for {query}")
                scored = task_candidate_scores(graph, query, 450)
                digest.update(json.dumps([(s, n.value) for s, n in scored]).encode())
    return dict(repeats=repeats, digest=digest.hexdigest(),
                median_ms={k: round(statistics.median(v), 5) for k, v in times.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--expected-source", type=Path, help="Verify the imported src directory")
    args = parser.parse_args()
    if args.expected_source and Path(graphician.__file__).resolve().parents[1] != args.expected_source.resolve():
        parser.error(f"unexpected graphician import from {graphician.__file__}")
    if args.repeats < 1 or not args.database.is_file():
        parser.error("provide an existing database and positive repeat count")
    print(json.dumps(benchmark(args.database, args.repeats)))
