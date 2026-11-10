"""Ablate exact indexed file paths mentioned in issue queries; no default changes."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from graphician.evaluation_retrieval import ranking_metrics
from graphician.persistence.store import GraphStore


def experiment(report: Path, workspace: Path, output: Path, *,
               absolute_suffix: bool = False) -> None:
    payload = report.read_bytes()
    baseline = json.loads(payload)
    if not baseline.get("complete"):
        raise ValueError("complete baseline required")
    results = []
    for result in baseline["results"]:
        root = workspace / result["instance_id"]
        row = result["measurements"][0]
        aggregate = result["measurements"][-1]
        if not aggregate["corpus_matches_indexed_hashes"]:
            raise ValueError("baseline corpus differs from index")
        with GraphStore(root / "graphician.db") as store:
            if store.get_metadata("indexed_commit") != aggregate["indexed_commit"]:
                raise ValueError("index revision changed since baseline")
            if (store.get_metadata("extraction_fingerprint")
                    != aggregate["indexed_extraction_fingerprint"]):
                raise ValueError("extractor changed since baseline")
            paths = []
            for name, expected in store.get_file_hashes().items():
                path = Path(name)
                path = path if path.is_absolute() else root / path
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                    raise ValueError("indexed file changed: " + str(path))
                if path.suffix == ".py":
                    paths.append(path.relative_to(root).as_posix())
        # Query-only signal: no patch labels participate in candidate selection.
        mentions = []
        for path in paths:
            if "/" not in path:
                continue
            prefix = r"(?<![\w.-])" if absolute_suffix else r"(?<![\w./-])"
            match = re.search(prefix + re.escape(path) + r"(?![\w./-])", row["query"])
            if match:
                mentions.append((match.start(), path))
        explicit = [path for _, path in sorted(mentions)]
        ranked = list(dict.fromkeys(explicit + row["graph_files"]))[:20]
        results.append({
            "instance_id": result["instance_id"], "explicit_paths": explicit,
            "baseline_files": row["graph_files"], "experiment_files": ranked,
            "baseline_reciprocal_rank": ranking_metrics(
                row["graph_files"], set(row["relevant_files"]))["reciprocal_rank"],
            "experiment_reciprocal_rank": ranking_metrics(
                ranked, set(row["relevant_files"]))["reciprocal_rank"],
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({
        "baseline_sha256": hashlib.sha256(payload).hexdigest(),
        "policy": "prepend exact case-sensitive indexed relative paths containing a slash, in mention order",
        "absolute_suffix": absolute_suffix,
        "note": "Public development ablation; no production ranking changes.",
        "results": results,
        "improved_cases": [row["instance_id"] for row in results
                           if row["experiment_reciprocal_rank"] > row["baseline_reciprocal_rank"]],
        "regressed_cases": [row["instance_id"] for row in results
                            if row["experiment_reciprocal_rank"] < row["baseline_reciprocal_rank"]],
        "baseline_mrr": sum(row["baseline_reciprocal_rank"] for row in results) / len(results),
        "experiment_mrr": sum(row["experiment_reciprocal_rank"] for row in results) / len(results),
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--absolute-suffix", action="store_true",
                        help="also recognize indexed paths at the end of absolute paths")
    args = parser.parse_args()
    experiment(args.report.resolve(), args.workspace.resolve(), args.output.resolve(),
               absolute_suffix=args.absolute_suffix)
