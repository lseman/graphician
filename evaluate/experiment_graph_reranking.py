"""Offline graph reranking ablation; never changes production search defaults.

Uses a fresh extraction and the configured development labels. Diffusion stays
inside the first 100 lexical candidates and their non-ambiguous CALLS edges.
Complete source-match tiers remain ordered. This is an original small ablation,
not a reproduction of RepoGraph or RepoHyper and not held-out evaluation.
"""

import argparse
import hashlib
import json
import statistics
import subprocess
import time
from collections import defaultdict, deque
from pathlib import Path
from tempfile import TemporaryDirectory

from graphician.analysis.search import hybrid_search
from graphician.core import EdgeKind, NodeId
from graphician.evaluation import _source_files, load_config
from graphician.evaluation_retrieval import _corpus_provenance, _labels, _relative, ranking_metrics
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.persistence.store import GraphStore


def rerank(graph, hits, weight):
    if not hits or weight == 0:
        return hits
    nodes = {hit["id"] for hit in hits}
    adjacency = {node: set() for node in nodes}
    for node in sorted(nodes):
        for target, edge in graph.out_neighbors(NodeId(node)):
            if (edge.kind is EdgeKind.CALLS and edge.confidence.value != "ambiguous"
                    and target.value in nodes and target.value != node):
                adjacency[node].add(target.value)
                adjacency[target.value].add(node)
    seed_ids = [hit["id"] for hit in hits if hit["kind"] in {"function", "method"}][:5]
    if not seed_ids:
        return hits
    restart = {node: (1 / len(seed_ids) if node in seed_ids else 0.0) for node in nodes}
    probability = dict(restart)
    for _ in range(30):
        sinks = sum(probability[node] for node, neighbors in adjacency.items() if not neighbors)
        updated = {node: (0.15 + 0.85 * sinks) * restart[node] for node in nodes}
        for node, neighbors in adjacency.items():
            if neighbors:
                for target in sorted(neighbors):
                    updated[target] += 0.85 * probability[node] / len(neighbors)
        probability = updated
    maximum = max(probability.values())
    positions = {hit["id"]: rank for rank, hit in enumerate(hits)}
    return sorted(hits, key=lambda hit: (
        -int(hit["score"]),
        -((1 - weight) * 61 / (61 + positions[hit["id"]])
          + weight * probability[hit["id"]] / maximum),
        positions[hit["id"]],
    ))


def preserve_file_slots(original, reranked):
    """Reorder symbols only within each source file's original result slots."""
    queues = defaultdict(deque)
    for hit in reranked:
        queues[hit["source_uri"]].append(hit)
    return [queues[hit["source_uri"]].popleft() for hit in original]


def experiment(root, config, weight):
    pipeline = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1)
    graph = pipeline.build(root)
    corpus = {_relative(root, str(path.resolve())): path for path in _source_files(root)}
    rows = []
    with TemporaryDirectory() as temporary, GraphStore(Path(temporary) / "graph.db") as store:
        store.save_graph(graph, pipeline._file_hashes)
        provenance = _corpus_provenance(root, corpus, store)
        for label in config.get("search_queries", []):
            files, symbols, status = _labels(label, graph, root, set(corpus))
            row = {"query": label["query"], "label_status": status}
            if status != "labeled":
                rows.append(row)
                continue
            hits = hybrid_search(graph, label["query"], limit=100, store=store)["results"]
            started = time.perf_counter()
            graph_ranked = rerank(graph, hits, weight)
            row["graph_rerank_ms"] = (time.perf_counter() - started) * 1000
            for strategy, ranked in (("baseline", hits), ("graph", graph_ranked),
                                     ("graph_within_file", preserve_file_slots(hits, graph_ranked))):
                ranked_files = list(dict.fromkeys(_relative(root, hit["source_uri"]) for hit in ranked
                                                 if hit["source_uri"] and _relative(root, hit["source_uri"]) in corpus))[:20]
                row[strategy + "_file_mrr"] = ranking_metrics(ranked_files, files)["reciprocal_rank"]
                if symbols:
                    row[strategy + "_symbol_mrr"] = ranking_metrics(
                        [hit["qualified_name"] for hit in ranked[:20]], symbols)["reciprocal_rank"]
                row[strategy + "_top_symbols"] = [hit["qualified_name"] for hit in ranked[:5]]
            rows.append(row)
    revision = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    working_commit = revision.stdout.strip() if revision.returncode == 0 else None
    summary = {"configured_commit": config["commit"], "working_commit": working_commit,
               "working_revision_matches_config": working_commit == config["commit"] if working_commit else None,
               "labels_sha256": hashlib.sha256(json.dumps(config.get("search_queries", []), sort_keys=True).encode()).hexdigest(), "graph_weight": weight,
               "candidate_limit": 100, "seed_limit": 5, "damping": 0.85, "iterations": 30,
               "query_count": len(rows), "evaluated_query_count": sum(row["label_status"] == "labeled" for row in rows),
               "scope": "development ablation; not held-out or agent-success evidence", **provenance}
    for metric in ("file_mrr", "symbol_mrr"):
        for strategy in ("baseline", "graph", "graph_within_file"):
            values = [row[strategy + "_" + metric] for row in rows if strategy + "_" + metric in row]
            summary[strategy + "_" + metric] = statistics.mean(values) if values else None
    return {"summary": summary, "queries": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-path", type=Path, required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--configs-dir", type=Path, default=Path("evaluate/configs"))
    parser.add_argument("--weight", type=float, default=0.15)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not 0 <= args.weight <= 1:
        parser.error("weight must be between zero and one")
    result = experiment(args.repo_path.resolve(), load_config(args.configs_dir, args.config), args.weight)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))
