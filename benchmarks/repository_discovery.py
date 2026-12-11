"""Measure file discovery latency and retained source paths on local repositories.

Run the same command before and after a change. This measures discovery only,
not full-build latency or semantic extraction accuracy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import subprocess
import time
from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def measure(root: Path, iterations: int) -> dict:
    root = root.resolve()
    pipeline = ExtractionPipeline(LanguageRegistry(), workers=1, processes=False)
    samples = []
    paths = None
    for _ in range(iterations):
        started = time.perf_counter()
        discovered = pipeline.discover_files(root)
        samples.append((time.perf_counter() - started) * 1000)
        current = [path.relative_to(root).as_posix() for path in discovered]
        if paths is not None and current != paths:
            raise RuntimeError("discovery paths changed between iterations")
        paths = current
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).split(b"\0")
    tracked_names = {name.decode("utf-8") for name in tracked if name}
    return {"root": str(root), "commit": commit, "median_ms": statistics.median(samples),
            "samples_ms": samples, "files": paths,
            "tracked_files_retained": sorted(tracked_names.intersection(paths or [])),
            "file_list_sha256": hashlib.sha256(json.dumps(paths).encode()).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repositories", nargs="+", type=Path)
    parser.add_argument("--iterations", type=int, default=9)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    report = {"repositories": [measure(root, args.iterations) for root in args.repositories]}
    if args.compare:
        baseline = json.loads(args.compare.read_text())
        changes = []
        for before, after in zip(baseline["repositories"], report["repositories"], strict=True):
            if (before["root"], before["commit"]) != (after["root"], after["commit"]):
                raise ValueError("comparison requires the same repository snapshots")
            changes.append({"root": after["root"],
                            "speedup": before["median_ms"] / after["median_ms"],
                            "before_ms": before["median_ms"], "after_ms": after["median_ms"],
                            "added": sorted(set(after["files"]) - set(before["files"])),
                            "removed": sorted(set(before["files"]) - set(after["files"]))})
        report["comparison"] = changes
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report.get("comparison", [
        {"root": row["root"], "files": len(row["files"]), "median_ms": row["median_ms"]}
        for row in report["repositories"]]), indent=2))


if __name__ == "__main__":
    main()
