"""Alternate baseline/candidate CLI searches on identical saved databases."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if __package__:
    from .competitive_check import distribution, measure_command
else:
    from competitive_check import distribution, measure_command


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--baseline-package", type=Path, required=True)
    parser.add_argument("--database", action="append", required=True, help="NAME=PATH")
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("repetitions must be positive")
    queries = {
        "controlled": ["py_root", "ts_root", "GoRoot"],
        "requests": ["rebuild_auth", "merge_environment_settings", "raise_for_status"],
        "ky": ["normalizeRetryOptions", "cloneDeep", "mergeHeaders"],
        "medium_python": ["hybrid_search", "load_graph", "ExtractionPipeline"],
        "stdlib_python": ["create_task", "urlopen", "message_from_string"],
    }
    databases = {}
    for entry in args.database:
        name, separator, path = entry.partition("=")
        if not separator or name not in queries or not Path(path).is_file():
            parser.error(f"unknown workload or missing database: {entry}")
        databases[name] = str(Path(path).resolve())
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=False)
    report = {"databases": databases, "baseline_package": str(args.baseline_package.resolve()),
              "candidate_package": str(Path(__file__).resolve().parents[1] / "src"), "runs": []}
    previous = os.environ.get("PYTHONPATH")
    try:
        expected = {}
        for repetition in range(args.repetitions):
            order = ("before", "after") if repetition % 2 == 0 else ("after", "before")
            for name, database in databases.items():
                for query in queries[name]:
                    for variant in order:
                        os.environ["PYTHONPATH"] = report["baseline_package" if variant == "before" else "candidate_package"]
                        artifact = workspace / f"{name}-{query}-{variant}-{repetition}.stdout"
                        command = [sys.executable, "-m", "graphician", "--db", database,
                                   "search", query, "--limit", "10"]
                        row = measure_command(command, artifact)
                        response = json.loads(artifact.read_text())
                        key = (name, query)
                        if key in expected and response != expected[key]:
                            raise RuntimeError(f"search response changed for {key}")
                        expected[key] = response
                        row.update(case=name, query=query, variant=variant, repetition=repetition)
                        report["runs"].append(row)
                        (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        if previous is None:
            os.environ.pop("PYTHONPATH", None)
        else:
            os.environ["PYTHONPATH"] = previous
    report["summary"] = {
        name: {variant: {
            "wall_ms": distribution([r["wall_ms"] for r in report["runs"]
                                     if r["case"] == name and r["variant"] == variant]),
            "peak_rss_mib": distribution([r["peak_rss_kib"] / 1024 for r in report["runs"]
                                          if r["case"] == name and r["variant"] == variant]),
        } for variant in ("before", "after")} for name in databases
    }
    report["all_responses_equal"] = True
    (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
