"""Measure first and warm MCP calls on Graphician's own repository database.

Run with python -m benchmarks.mcp_context_latency from the repository root.
The first call per tool shares a server with earlier tools. Initialization
is excluded. Compare response digests only with identical indexed data.
"""

import argparse
import hashlib
import json
import statistics
from pathlib import Path

from benchmarks.mcp_workflows import Client, unpack

CALLS = [
    ("search_graph", {"query": "_minimal_context"}),
    ("context_pack", {"query": "how does graphician resolve ambiguous symbol names"}),
    ("minimal_context", {"target": "_minimal_context", "include_source": True}),
    ("impact_analysis", {
        "target": "file::src/graphician/interfaces/cli/response/context.py::_minimal_context",
        "direction": "in",
        "max_hops": 2,
    }),
]


# Distinct warm queries use the same tool and database but no repeated query text.
MIXED_QUERIES = {
    "search_graph": [
        "hybrid_search", "GraphStore", "refresh_embeddings", "load_query_graph",
        "semantic_ranking", "build_context_pack", "context_seeds", "NodeKind",
    ],
    "context_pack": [
        "how are embeddings refreshed", "where are graph edges persisted",
        "how are search candidates ranked", "how is a token budget enforced",
        "what handles incremental file updates", "where is the trigram index built",
        "how are source excerpts selected", "how is snapshot isolation maintained",
    ],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("graphician.db"))
    parser.add_argument("--warm", type=int, default=11)
    parser.add_argument("--mixed", action="store_true", help="run distinct warm search and context queries")
    args = parser.parse_args()
    if args.warm < 1 or not args.db.is_file():
        parser.error("provide an existing database and at least one warm iteration")
    root = Path(__file__).resolve().parents[1]
    client = Client(root / "src", args.db.resolve(), root)
    try:
        client.request("initialize")
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        for name, arguments in CALLS:
            if args.mixed and name not in MIXED_QUERIES:
                continue
            requests = ([arguments, *({"query": q} for q in MIXED_QUERIES[name])]
                        if args.mixed else [arguments] * (args.warm + 1))
            times = []
            digests = set()
            for request in requests:
                response, elapsed, _ = client.request("tools/call", {
                    "name": name, "arguments": request,
                })
                result = unpack(response)
                if response.get("result", {}).get("isError") or "error" in result:
                    raise RuntimeError(f"{name} failed with {result}")
                times.append(elapsed)
                digests.add(hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest())
            print(json.dumps({
                "tool": name,
                "mixed": args.mixed,
                "first_ms": times[0],
                "warm_median_ms": statistics.median(times[1:]),
                "warm_ms": times[1:],
                "response_sha256": sorted(digests),
            }), flush=True)
    finally:
        client.close()


if __name__ == "__main__":
    main()
