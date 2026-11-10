"""Compare complete issue pilots only when tasks, labels and source corpora match."""

import argparse
import hashlib
import json
from pathlib import Path

from graphician.evaluation_retrieval import ranking_metrics


def compare(before_path: Path, after_path: Path, output: Path) -> None:
    before_bytes, after_bytes = before_path.read_bytes(), after_path.read_bytes()
    before, after = json.loads(before_bytes), json.loads(after_bytes)
    if not before.get("complete") or not after.get("complete"):
        raise ValueError("both reports must be complete")
    if before["manifest"] != after["manifest"]:
        raise ValueError("task selection, dataset snapshot, queries or labels differ")
    rows = []
    for old, new in zip(before["results"], after["results"], strict=True):
        if old["instance_id"] != new["instance_id"]:
            raise ValueError("task order differs")
        a, b = old["measurements"][-1], new["measurements"][-1]
        for field in ("indexed_commit", "corpus_sha256", "corpus_file_count"):
            if a[field] != b[field]:
                raise ValueError(f"{old['instance_id']}: {field} differs")
        if not all(report["corpus_matches_indexed_hashes"]
                   and report["graph_revision_matches_config"] for report in (a, b)):
            raise ValueError("index/source provenance mismatch")
        x, y = old["measurements"][0], new["measurements"][0]
        if (x["label_status"] != "labeled" or y["label_status"] != "labeled"
                or x["query"] != y["query"] or x["relevant_files"] != y["relevant_files"]):
            raise ValueError("queries or labels do not match")
        labels = set(x["relevant_files"])
        rows.append({
            "instance_id": old["instance_id"],
            "before_rr": ranking_metrics(x["graph_files"], labels)["reciprocal_rank"],
            "after_rr": ranking_metrics(y["graph_files"], labels)["reciprocal_rank"],
            "ranking_changed": x["graph_files"] != y["graph_files"],
            "before_nodes": a["graph_node_count"], "after_nodes": b["graph_node_count"],
            "before_edges": a["graph_edge_count"], "after_edges": b["graph_edge_count"],
        })
    if len(rows) != len(before["manifest"]["tasks"]) or not rows:
        raise ValueError("report does not cover its frozen selection")
    result = {
        "before_sha256": hashlib.sha256(before_bytes).hexdigest(),
        "after_sha256": hashlib.sha256(after_bytes).hexdigest(), "rows": rows,
        "before_mrr": sum(row["before_rr"] for row in rows) / len(rows),
        "after_mrr": sum(row["after_rr"] for row in rows) / len(rows),
        "note": "Public development localization comparison. Graph size is not an accuracy metric.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compare(args.before, args.after, args.output)
