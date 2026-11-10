"""Measure bounded symbol/snippet presence and stored-snippet completeness, not answer quality."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import subprocess
from pathlib import Path

from graphician.analysis.search import hybrid_search
from graphician.evaluation import load_config
from graphician.evaluation_retrieval import _definition_provenance
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.interfaces.cli.response import _minimal_context
from graphician.persistence.store import GraphStore


def benchmark(root: Path, config_path: Path, budgets: list[int], *,
              include_source: bool = False, source_char_limit: int = 2000, seed_limit: int = 1,
              direction: str = "both", edge_kinds: list[str] | None = None) -> dict:
    root = root.resolve()
    config_path = config_path.resolve()
    if not budgets or any(budget < 0 or budget > 32_000 for budget in budgets):
        raise ValueError("budgets must be between 0 and 32000")
    if not 0 <= source_char_limit <= 10000:
        raise ValueError("source_char_limit must be between 0 and 10000")
    if not 1 <= seed_limit <= 10:
        raise ValueError("seed_limit must be between 1 and 10")
    config = load_config(config_path.parent, config_path.stem)
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if commit != config["commit"]:
        raise ValueError("checkout commit does not match benchmark config")
    if not config.get("search_queries"):
        raise ValueError("benchmark config needs search queries")
    rows = []
    database = root / "graphician.db"
    if not database.is_file():
        raise FileNotFoundError(database)
    with GraphStore(database) as store:
        graph = store.load_graph()
        index = {key: store.get_metadata(key) for key in ("indexed_commit", "extraction_fingerprint")}
        if index["indexed_commit"] != commit:
            raise ValueError("indexed commit does not match benchmark checkout")
        if index["extraction_fingerprint"] != extraction_fingerprint():
            raise ValueError("index uses a different extractor; rebuild before benchmarking")
        definitions = _definition_provenance(graph, root)
        corpus = {}
        for name, expected in store.get_file_hashes().items():
            path = Path(name)
            path = path if path.is_absolute() else root / path
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError("indexed source changed: " + name)
            corpus[path.relative_to(root).as_posix()] = actual
        corpus_hash = hashlib.sha256(json.dumps(corpus, sort_keys=True).encode()).hexdigest()
        for query in config.get("search_queries", []):
            labels = set(query.get("relevant_symbols", []))
            if not labels:
                raise ValueError("every query needs explicit relevant_symbols")
            unavailable = sorted(label for label in labels if graph.find_by_qname(label) is None)
            hits = hybrid_search(graph, query["query"], limit=seed_limit, store=store)["results"]
            seeds = list(dict.fromkeys(hit["qualified_name"] for hit in hits))
            for budget in budgets:
                share, remainder = divmod(budget, len(seeds)) if seeds else (0, 0)
                contexts = []
                for position, seed in enumerate(seeds):
                    allocation = share + (position < remainder)
                    context = _minimal_context(graph, {
                        "target": seed, "token_budget": allocation, "max_hops": 2, "limit": 50,
                        "include_source": include_source, "source_char_limit": source_char_limit,
                        "direction": direction, "edge_kinds": edge_kinds,
                    })
                    measured_context = sum(
                        (len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                        for record in context.get("nodes", []) + context.get("edges", []))
                    if measured_context != context.get("used_tokens", 0) or measured_context > allocation:
                        raise RuntimeError("context response violates its record-budget contract")
                    contexts.append(context)
                nodes = [node for context in contexts for node in context.get("nodes", [])]
                edges = [edge for context in contexts for edge in context.get("edges", [])]
                returned = {node["qualified_name"] for node in nodes}
                snippets = {}
                for node in nodes:
                    text = node.get("source_text")
                    name = node["qualified_name"]
                    if isinstance(text, str) and len(text) > len(snippets.get(name, "")):
                        snippets[name] = text
                complete = set()
                for label in labels & snippets.keys():
                    stored = graph.node(graph.find_by_qname(label)).source_text
                    if not stored or not stored.startswith(snippets[label]):
                        raise RuntimeError("returned snippet does not match indexed source")
                    if stored == snippets[label]:
                        complete.add(label)
                # Duplicate records across seeds are charged, not hidden by deduplication.
                measured = sum(context.get("used_tokens", 0) for context in contexts)
                if measured > budget:
                    raise RuntimeError("combined contexts exceed the shared budget")
                rows.append({
                    "query": query["query"], "budget": budget, "seeds": seeds,
                    "relevant_symbols": sorted(labels), "unavailable_symbols": unavailable,
                    "returned_relevant_symbols": sorted(labels & returned),
                    "symbol_presence_recall": len(labels & returned) / len(labels),
                    "snippet_presence_recall": len(labels & snippets.keys()) / len(labels),
                    "stored_snippet_complete_recall": len(complete) / len(labels),
                    "complete_stored_snippet_symbols": sorted(complete),
                    "record_tokens_estimate": measured, "node_count": len(returned),
                    "node_record_count": len(nodes), "edge_count": len(edges),
                    "truncation_reasons": sorted({reason for context in contexts
                                                   for reason in context.get("truncation_reasons", [])}),
                    "returned_contexts": contexts,
                })
    return {
        "format_version": 5, "commit": commit, "config": config,
        "index": index, **definitions,
        "context_function_sha256": hashlib.sha256(inspect.getsource(_minimal_context).encode()).hexdigest(),
        "benchmark_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "indexed_corpus_sha256": corpus_hash, "indexed_corpus_file_count": len(corpus),
        "corpus_scope": "Indexed files; every indexed source hash verified before evaluation",
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "graph_nodes": graph.node_count(), "graph_edges": graph.edge_count(),
        "scope": "Top-N search seeds share one budget equally (remainder to earlier seeds). "
                 "Two-hop minimal_context, at most 50 nodes per seed; duplicate records are charged. "
                 "Measures symbol/snippet presence and completeness relative to indexed snippets, not "
                 "answer sufficiency, agent success, or held-out generalization.",
        "token_estimator": "Per-record ASCII JSON UTF-8 bytes / 4 rounded up; envelope excluded",
        "seed_limit": seed_limit, "direction": direction, "edge_kinds": edge_kinds,
        "includes_source_text": include_source, "source_char_limit": source_char_limit,
        "rows": rows,
        "summary": [{"budget": budget, **{
            "mean_" + metric: sum(row[metric] for row in rows if row["budget"] == budget)
            / max(1, sum(row["budget"] == budget for row in rows))
            for metric in ("symbol_presence_recall", "snippet_presence_recall", "stored_snippet_complete_recall")
        }} for budget in budgets],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--budgets", type=int, nargs="+", default=[1000, 4000])
    parser.add_argument("--direction", choices=["in", "out", "both"], default="both")
    parser.add_argument("--edge-kinds", nargs="*", default=None)
    parser.add_argument("--seed-limit", type=int, default=1)
    parser.add_argument("--include-source", action="store_true")
    parser.add_argument("--source-char-limit", type=int, default=2000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = benchmark(args.repo, args.config, args.budgets, include_source=args.include_source,
                       source_char_limit=args.source_char_limit, seed_limit=args.seed_limit,
                       direction=args.direction, edge_kinds=args.edge_kinds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
