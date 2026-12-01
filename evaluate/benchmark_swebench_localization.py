"""Public issue localization pilot; never applies patches or executes target code."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from graphician.evaluation_retrieval import evaluate_retrieval
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.persistence.store import GraphStore


def run(dataset: Path, workspace: Path, output: Path, repo: str = "psf/requests") -> None:
    payload = dataset.read_bytes()
    rows = json.loads(payload)["rows"]
    expected_counts = {"psf/requests": 6, "pylint-dev/pylint": 6, "pallets/flask": 3}
    if repo not in expected_counts:
        raise ValueError("repository has no fixed pilot selection")
    tasks = sorted((row for row in rows if row["repo"] == repo),
                   key=lambda row: row["instance_id"])
    if (len(tasks) != expected_counts[repo]
            or len({task["instance_id"] for task in tasks}) != expected_counts[repo]):
        raise ValueError("expected all distinct repository tasks from SWE-bench Lite test")
    workspace.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": "princeton-nlp/SWE-bench_Lite", "split": "test",
        "dataset_snapshot_sha256": hashlib.sha256(payload).hexdigest(),
        "selection": f"all {repo} rows, sorted by instance_id",
        "evaluation_kind": "public_issue_file_localization",
        "note": "Development pilot; patch files are labels only. No repair or agent-success measurement.",
        "tasks": [{"instance_id": task["instance_id"], "base_commit": task["base_commit"],
                   "query": task["problem_statement"],
                   "relevant_files": sorted(set(re.findall(r"^--- a/(.+)$", task["patch"], re.M)))}
                  for task in tasks],
    }
    if any(not task["relevant_files"] for task in manifest["tasks"]):
        raise ValueError("every task must have existing-file patch labels")
    # Freeze selection, queries, and labels before the first index/search.
    manifest_path = workspace / "manifest.json"
    frozen = json.dumps(manifest, indent=2) + "\n"
    if manifest_path.exists() and manifest_path.read_text() != frozen:
        raise ValueError("workspace contains a different frozen manifest")
    manifest_path.write_text(frozen)
    results = []
    for task in manifest["tasks"]:
        root = workspace / task["instance_id"]
        created = not root.exists()
        if not root.exists():
            first_checkout = workspace / manifest["tasks"][0]["instance_id"]
            source = (str(first_checkout) if first_checkout.exists()
                      else f"https://github.com/{repo}.git")
            subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout",
                            source, str(root)], check=True)
        dirty = subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
            text=True)
        if dirty.strip() and not created:
            raise ValueError("refusing to switch a checkout with tracked changes: " + str(root))
        subprocess.run(["git", "-C", str(root), "checkout", "--quiet", "--detach",
                        task["base_commit"]], check=True)
        head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                       text=True).strip()
        if head != task["base_commit"]:
            raise RuntimeError("checkout does not match task base")
        database = root / "graphician.db"
        subprocess.run([sys.executable, "-m", "graphician", "--db", str(database),
                        "build", str(root), "--python", "--force"], check=True)
        with GraphStore(database) as store:
            if (store.get_metadata("indexed_commit") != head
                    or store.get_metadata("extraction_fingerprint") != extraction_fingerprint()):
                raise RuntimeError("index provenance mismatch")
            files = []
            for name, expected in store.get_file_hashes().items():
                path = Path(name)
                path = path if path.is_absolute() else root / path
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                    raise RuntimeError("indexed source changed: " + name)
                if path.suffix == ".py":
                    files.append(path)
            measured = evaluate_retrieval(root, store, {
                "commit": head, "evaluation_note": manifest["note"],
                "search_queries": [{"query": task["query"],
                                    "relevant_files": task["relevant_files"]}],
            }, files)
        results.append({"instance_id": task["instance_id"], "measurements": measured})
        scored = [row for result in results for row in result["measurements"]
                  if row.get("label_status") == "labeled"]
        report = {
            "manifest": manifest, "results": results,
            "completed_tasks": len(results), "selected_tasks": len(tasks),
            "labeled_tasks": len(scored),
            "complete": len(results) == len(tasks),
            "mean_graph_reciprocal_rank": (
                sum(row["graph_reciprocal_rank"] for row in scored) / len(scored)
                if scored else None),
            "mean_lexical_reciprocal_rank": (
                sum(row["lexical_reciprocal_rank"] for row in scored) / len(scored)
                if scored else None),
            "mean_bm25_reciprocal_rank": (
                sum(row["bm25_reciprocal_rank"] for row in scored) / len(scored)
                if scored else None),
        }
        output.write_text(json.dumps(report, indent=2) + "\n")
        print(task["instance_id"], "finished", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="JSON snapshot with a rows array")
    parser.add_argument("workspace", type=Path, help="dedicated disposable checkout directory")
    parser.add_argument("output", type=Path)
    parser.add_argument("--repo", default="psf/requests",
                        choices=["psf/requests", "pylint-dev/pylint", "pallets/flask"])
    args = parser.parse_args()
    run(args.dataset.resolve(), args.workspace.resolve(), args.output.resolve(), args.repo)
