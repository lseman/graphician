"""Compare warm semantic search using a shared database and different PYTHONPATHs."""
import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

from graphician.analysis.search.semantic_channel import encode_query
from graphician.interfaces.cli.response import _minimal_context
from graphician.persistence.store import GraphStore

QUERIES = (
    "how are function calls resolved",
    "where are embeddings persisted",
    "how does graph traversal handle cycles",
    "what validates the MCP tool arguments",
    "how are changed files indexed",
    "where are symbol names normalized",
)


def benchmark(database, repeats):
    digest = hashlib.sha256()
    timings = {}

    def measure(label, run):
        expected = run()
        digest.update(json.dumps(expected, sort_keys=True, allow_nan=False).encode())
        samples = timings.setdefault(label, [])
        for _ in range(repeats):
            start = time.perf_counter_ns()
            actual = run()
            samples.append((time.perf_counter_ns() - start) / 1e6)
            if expected != actual:
                raise ValueError(f"unstable results for {label}")

    with GraphStore(database) as store:
        graph = store.load_graph()
        models = store.embedding_models()
        if not models:
            raise ValueError("database has no embeddings")

        def model_names():
            if hasattr(store, "embedding_model_names"):
                return store.embedding_model_names()
            return [name for name, _ in store.embedding_models()]

        measure("model_names", model_names)
        for query in QUERIES:
            for name, _ in models:
                vector = encode_query(name, query)
                if vector is None:
                    raise ValueError(f"no local encoder for {name}")
                for limit in (20, 150, 450):
                    def search(query=query, limit=limit, name=name, vector=vector):
                        return store.semantic_search(query, limit, model=name, query_vector=vector)

                    measure(f"{name}/{limit}", search)
            measure("minimal_context", lambda q=query: _minimal_context(graph, {"target": q}, store=store))
    return dict(models=models, queries=len(QUERIES), repeats=repeats, digest=digest.hexdigest(),
                median_ms={key: round(statistics.median(values), 6) for key, values in timings.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    if args.repeats < 1 or not args.database.is_file():
        parser.error("provide an existing database and positive repeat count")
    print(json.dumps(benchmark(args.database, args.repeats)))
