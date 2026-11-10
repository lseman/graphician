"""Compare full issue retrieval, title-only retrieval, and file-rank fusion."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from graphician.analysis.search import hybrid_search
from graphician.evaluation_retrieval import _relative, ranking_metrics
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.persistence.store import GraphStore


def experiment(report: Path, workspace: Path, output: Path) -> None:
    payload = report.read_bytes()
    baseline = json.loads(payload)
    if not baseline.get("complete"):
        raise ValueError("complete baseline required")
    results = []
    for result in baseline["results"]:
        root = workspace / result["instance_id"]
        row = result["measurements"][0]
        aggregate = result["measurements"][-1]
        title = row["query"].strip().splitlines()[0]
        with GraphStore(root / "graphician.db") as store:
            if (store.get_metadata("indexed_commit") != aggregate["indexed_commit"]
                    or store.get_metadata("extraction_fingerprint") != extraction_fingerprint()):
                raise ValueError("index provenance mismatch")
            corpus = set()
            for name, expected in store.get_file_hashes().items():
                path = Path(name)
                path = path if path.is_absolute() else root / path
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                    raise ValueError("indexed source changed: " + str(path))
                if path.suffix == ".py":
                    corpus.add(path.relative_to(root).as_posix())
            graph = store.load_graph()
            rankings = {}
            for mode, query in (("full", row["query"]), ("title", title)):
                hits = hybrid_search(graph, query, limit=100, store=store)["results"]
                rankings[mode] = list(dict.fromkeys(
                    path for hit in hits if hit["source_uri"]
                    and (path := _relative(root, hit["source_uri"])) in corpus))[:20]
        if rankings["full"] != row["graph_files"]:
            raise ValueError("full-query ranking changed since baseline")
        scores: dict[str, float] = {}
        for ranking in rankings.values():
            for rank, path in enumerate(ranking, 1):
                scores[path] = scores.get(path, 0.0) + 1 / (60 + rank)
        rankings["fusion"] = sorted(scores, key=lambda path: (-scores[path], path))[:20]
        labels = set(row["relevant_files"])
        results.append({
            "instance_id": result["instance_id"], "title": title,
            "query_characters": len(row["query"]), "rankings": rankings,
            "reciprocal_ranks": {mode: ranking_metrics(files, labels)["reciprocal_rank"]
                                 for mode, files in rankings.items()},
        })
        print(result["instance_id"], results[-1]["reciprocal_ranks"], flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({
        "baseline_sha256": hashlib.sha256(payload).hexdigest(),
        "policy": "first nonempty issue line; equal file RRF with k=60 and top-20 lists",
        "note": "Public development ablation; no production search changes.",
        "results": results,
        "mrr": {mode: sum(row["reciprocal_ranks"][mode] for row in results) / len(results)
                for mode in ("full", "title", "fusion")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    experiment(args.report.resolve(), args.workspace.resolve(), args.output.resolve())
