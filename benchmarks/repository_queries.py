"""Repeatable query latency/ranking comparison on existing repository indexes.

Run with the same databases, interpreter, queries and iteration count before
and after a change. This measures retrieval latency and ranking stability,
not localization accuracy or agent task success. Indexing is a separate step.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import statistics
import time
from pathlib import Path
from typing import Any

from graphician.analysis.search import hybrid_search
from graphician.interfaces.cli.response import _minimal_context, tool_response_cached
from graphician.persistence.store import GraphStore

QUERIES = (
    "search", "index", "cache", "parse", "cluster", "resolve",
    "how are graph communities detected",
    "how are function calls resolved",
    "incremental file updates",
    "where are search results ranked",
    "how is source code parsed",
    "zz_unmatched_identifier_9741",
)


def distribution(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    return {"median_ms": round(statistics.median(ordered), 3),
            "p95_ms": round(ordered[math.ceil(len(ordered) * .95) - 1], 3)}


def measure(name: str, database: Path, iterations: int, *, check_context: bool = False) -> dict[str, Any]:
    with GraphStore(database) as store:
        started = time.perf_counter()
        graph = store.load_graph()
        load_ms = (time.perf_counter() - started) * 1000
        corpus = json.dumps(store.get_file_hashes(), sort_keys=True).encode()
        rows = []
        for query in QUERIES:
            started = time.perf_counter()
            result = hybrid_search(graph, query, limit=10, store=store)
            first_ms = (time.perf_counter() - started) * 1000
            samples = []
            for _ in range(iterations):
                started = time.perf_counter()
                repeated = hybrid_search(graph, query, limit=10, store=store)
                samples.append((time.perf_counter() - started) * 1000)
                if repeated != result:
                    raise RuntimeError("ranking changed between identical queries")
            rows.append({"query": query, "first_ms": round(first_ms, 3),
                         **distribution(samples), "samples_ms": samples,
                         "results": result["results"]})
        indexed_commit = store.get_metadata("indexed_commit")
        nodes, edges = graph.node_count(), graph.edge_count()
        context_checks = []
        if check_context:
            for query in QUERIES[6:11]:
                budget = 2400
                context = _minimal_context(graph, {
                    "target": query, "include_source": True, "token_budget": budget,
                    "seed_limit": 3, "limit": 20, "max_edges": 30,
                }, store=store)
                if "error" in context or not context["nodes"]:
                    raise RuntimeError("question failed to retrieve context: " + query)
                records = context["nodes"] + context["edges"]
                measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                               for record in records)
                if measured != context["used_tokens"] or measured > budget:
                    raise RuntimeError("question context exceeded its record budget")
                names = {node["qualified_name"] for node in context["nodes"]}
                if len(names) > 20 or len(context["edges"]) > 30:
                    raise RuntimeError("question context exceeded node/edge limits")
                if any(edge["source"] not in names or edge["target"] not in names
                       for edge in context["edges"]):
                    raise RuntimeError("context edge has a missing endpoint")
                source_count = 0
                for node in context["nodes"]:
                    if "source_text" not in node:
                        continue
                    node_id = graph.find_by_qname(node["qualified_name"])
                    stored = graph.node(node_id) if node_id is not None else None
                    if stored is None or not (stored.source_text or "").startswith(node["source_text"]):
                        raise RuntimeError("context source differs from indexed source")
                    source_count += bool(node["source_text"])
                if not source_count:
                    raise RuntimeError("question context contains no source")
                context_checks.append({"query": query, "used_tokens": measured,
                                       "nodes": len(names), "source_records": source_count,
                                       "resolved_seeds": context.get("resolved_seeds", [])})
    # Includes connection setup, freshness checks and response serialization
    # preparation, using the same entry point as the persistent worker.
    tool_samples = []
    for query in QUERIES:
        tool_response_cached(str(database), "search", {"query": query, "no_hints": True})
        for _ in range(iterations):
            started = time.perf_counter()
            tool_response_cached(str(database), "search", {"query": query, "no_hints": True})
            tool_samples.append((time.perf_counter() - started) * 1000)
    return {"repository": name, "database": str(database), "indexed_commit": indexed_commit,
            "corpus_sha256": hashlib.sha256(corpus).hexdigest(), "nodes": nodes, "edges": edges,
            "load_ms": round(load_ms, 3), "queries": rows,
            "question_context_checks": context_checks,
            "warm_search": distribution([sample for row in rows for sample in row["samples_ms"]]),
            "warm_tool": distribution(tool_samples)}


def compare(current: dict, previous: dict) -> list[dict]:
    rows = []
    for repo, before in zip(current["repositories"], previous["repositories"], strict=True):
        if any(repo[key] != before[key] for key in (
                "repository", "indexed_commit", "corpus_sha256", "nodes", "edges")):
            raise ValueError("comparison requires the same repository index snapshots")
        changed = []
        for after_query, before_query in zip(repo["queries"], before["queries"], strict=True):
            if after_query["query"] != before_query["query"]:
                raise ValueError("comparison queries differ")
            if after_query["results"] != before_query["results"]:
                changed.append(after_query["query"])
        rows.append({"repository": repo["repository"], "changed_results": changed,
                     "warm_search_speedup": round(before["warm_search"]["median_ms"]
                                                  / repo["warm_search"]["median_ms"], 2),
                     "warm_tool_speedup": round(before["warm_tool"]["median_ms"]
                                                / repo["warm_tool"]["median_ms"], 2)})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", action="append", required=True, help="NAME=PATH")
    parser.add_argument("--iterations", type=int, default=7)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--check-context", action="store_true",
                        help="Check question resolution, budgets, edge endpoints and indexed snippets")
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    databases = []
    for entry in args.database:
        name, separator, value = entry.partition("=")
        path = Path(value).resolve()
        if not name or not separator or not path.is_file():
            parser.error("each database must be NAME=PATH to an existing index")
        databases.append((name, path))
    report = {"python": platform.python_version(), "iterations": args.iterations,
              "measurement": "local retrieval latency and ranking stability; no accuracy labels",
              "repositories": [measure(name, path, args.iterations, check_context=args.check_context)
                               for name, path in databases]}
    if args.compare:
        report["comparison"] = compare(report, json.loads(args.compare.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report.get("comparison", [
        {key: repo[key] for key in ("repository", "nodes", "edges", "warm_search", "warm_tool")}
        for repo in report["repositories"]]), indent=2))


if __name__ == "__main__":
    main()
