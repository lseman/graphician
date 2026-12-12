"""Repeat actual tool builds and fresh-process queries on frozen source copies.

Reuses the existing independent declaration oracle and native-index adapters.
Fresh processes do not imply cold filesystem caches. Retrieval output contracts
differ, so query timings measure command costs, not equal retrieval quality.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import subprocess
import sys
import tokenize
from pathlib import Path

if __package__:
    from .alternatives_corpus import corpus
    from .compare_alternatives import TOOLS, digest, python_gold, real_case, run_tool
else:
    from alternatives_corpus import corpus
    from compare_alternatives import TOOLS, digest, python_gold, real_case, run_tool


def distribution(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"median": statistics.median(values), "min": min(values), "max": max(values),
            "p95": ordered[math.ceil(len(values) * .95) - 1]}


def measure_command(command: list[str], artifact: Path, *, allow_ambiguous: bool = False) -> dict:
    memory_file = artifact.with_suffix(".measurement.json")
    # A separate wrapper gives each command its own child-usage counters;
    # wrapper startup is outside the measured interval.
    wrapper = (
        "import json,resource,subprocess,sys,time; from pathlib import Path; "
        "start=time.perf_counter(); result=subprocess.run(sys.argv[2:]); "
        "Path(sys.argv[1]).write_text(json.dumps({'wall_ms':(time.perf_counter()-start)*1000,"
        "'peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,"
        "'returncode':result.returncode})); "
        "sys.exit(result.returncode)"
    )
    completed = subprocess.run(
        [sys.executable, "-c", wrapper, str(memory_file), *command],
        capture_output=True, text=True, timeout=120,
    )
    artifact.write_text(completed.stdout)
    artifact.with_suffix(".stderr").write_text(completed.stderr)
    ambiguous = completed.returncode == 3 and completed.stdout.startswith("Ambiguous:")
    if completed.returncode and not (allow_ambiguous and ambiguous):
        raise RuntimeError(f"command failed: {command}: {completed.stderr[-2000:]}")
    return {"command": command, "status": "ambiguous" if ambiguous else "ok",
            **json.loads(memory_file.read_text()),
            "stdout_sha256": hashlib.sha256(completed.stdout.encode()).hexdigest()}


def query_command(tool: str, root: Path, output: Path, query: str) -> list[str]:
    if tool == "graphician":
        return [sys.executable, "-m", "graphician", "--db", str(output / "graphician.db"),
                "search", query, "--limit", "10"]
    if tool == "codegraph":
        return ["codegraph", "query", query, "--path", str(root), "--json", "--limit", "10"]
    return ["graphify", "query", query, "--graph", str(output / "graphify-out/graph.json"),
            "--budget", "2000"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--requests", type=Path, required=True)
    parser.add_argument("--ky", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--stdlib", type=Path, help="Additional independent CPython stdlib source scope")
    parser.add_argument("--only-stdlib", action="store_true")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("repetitions must be positive")
    if args.only_stdlib and args.stdlib is None:
        parser.error("--only-stdlib requires --stdlib")
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=False)
    project = Path(__file__).resolve().parents[1]
    controlled = corpus()
    for symbol in controlled["symbols"]:
        symbol["kind"] = "class" if symbol["name"].endswith(("Base", "Child", "Bench")) else "function"
    files = {p.relative_to(project / "src").as_posix(): p.read_text()
             for p in sorted((project / "src/graphician").rglob("*.py"))}
    cases = {
        "controlled": controlled,
        "requests": real_case("requests", args.requests.resolve(), project / "evaluate/configs"),
        "ky": real_case("ky", args.ky.resolve(), project / "evaluate/configs"),
        "medium_python": {"files": files, "symbols": python_gold(files), "edges": [],
                          "call_checks": [], "closed_call_universe": False,
                          "description": "Graphician Python package snapshot; AST declaration oracle only"},
    }
    if args.stdlib is not None:
        root = args.stdlib.resolve()
        excluded = {"site-packages", "test", "tests", "idlelib", "turtledemo", "ensurepip", "__pycache__"}
        stdlib_files = {}
        for path in sorted(root.rglob("*.py")):
            relative = path.relative_to(root)
            if not excluded.intersection(relative.parts):
                with tokenize.open(path) as source:
                    stdlib_files[relative.as_posix()] = source.read()
        cases["stdlib_python"] = {
            "files": stdlib_files, "symbols": python_gold(stdlib_files), "edges": [],
            "call_checks": [], "closed_call_universe": False,
            "description": "Independent CPython stdlib snapshot, excluding tests/site packages; AST declarations only",
        }
        if args.only_stdlib:
            cases = {"stdlib_python": cases["stdlib_python"]}
    (workspace / "manifest.json").write_text(json.dumps(cases, indent=2) + "\n")
    from graphician.extraction.fingerprint import extraction_fingerprint

    report = {"versions": {
        "python": sys.version,
        "codegraph": subprocess.check_output(["codegraph", "--version"], text=True).strip(),
        "graphify": subprocess.check_output(["graphify", "--version"], text=True).strip(),
        "graphician_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "graphician_extraction_fingerprint": extraction_fingerprint(),
    }, "notes": ["Installed executable versions, not necessarily versions in repos/",
                  "Graphify code-only, clustering disabled; Graphician single extraction worker",
                  "OS page cache not cleared; fresh-process latency only",
                  "Query output contracts differ; retrieval relevance not scored",
                  "Linux child resource peak RSS: largest process, not simultaneous process-tree RSS",
                  "Development cases; medium Python source belongs to Graphician"],
        "runs": [], "queries": [], "startup": [], "summary": {}}

    def save() -> None:
        (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")

    for repetition in range(args.repetitions):
        order = TOOLS[repetition % len(TOOLS):] + TOOLS[:repetition % len(TOOLS)]
        for name, case in cases.items():
            for tool in order:
                row = run_tool(tool, name, case, workspace / f"trial-{repetition}")
                row["repetition"] = repetition
                report["runs"].append(row)
                save()
                print(json.dumps({k: row.get(k) for k in (
                    "tool", "case", "status", "build_wall_seconds", "symbol_covered", "symbol_total")}), flush=True)
                if row["status"] != "ok":
                    raise RuntimeError("build failed; inspect saved report")

    queries = {"controlled": ["py_root", "ts_root", "GoRoot"],
               "requests": ["rebuild_auth", "merge_environment_settings", "raise_for_status"],
               "ky": ["normalizeRetryOptions", "cloneDeep", "mergeHeaders"],
               "medium_python": ["hybrid_search", "load_graph", "ExtractionPipeline"]}
    queries["stdlib_python"] = ["create_task", "urlopen", "message_from_string"]
    query_dir = workspace / "queries"
    query_dir.mkdir()
    for repetition in range(args.repetitions):
        order = TOOLS[repetition % len(TOOLS):] + TOOLS[:repetition % len(TOOLS)]
        for name, names in queries.items():
            if name not in cases:
                continue
            for query in names:
                for tool in order:
                    run = workspace / "trial-0" / name / tool
                    artifact = query_dir / f"{name}-{tool}-{query}-{repetition}.stdout"
                    row = measure_command(query_command(tool, run / "source", run / "output", query), artifact,
                                          allow_ambiguous=name == "stdlib_python" and tool == "graphify")
                    if row["status"] == "ambiguous":
                        paths = {"create_task": "asyncio/tasks.py", "urlopen": "urllib/request.py",
                                 "message_from_string": "email/__init__.py"}
                        qualified = f"{paths[query]}::.{query}()"
                        retry = measure_command(query_command(tool, run / "source", run / "output", qualified),
                                                artifact.with_name(artifact.stem + "-qualified.stdout"))
                        retry["ambiguous_attempt"] = row
                        retry["total_wall_ms"] = row["wall_ms"] + retry["wall_ms"]
                        retry["peak_rss_kib"] = max(row["peak_rss_kib"], retry["peak_rss_kib"])
                        row = retry
                    row.update(tool=tool, case=name, query=query, repetition=repetition)
                    report["queries"].append(row)
                    save()

    for repetition in range(7):
        for tool in TOOLS[repetition % 3:] + TOOLS[:repetition % 3]:
            command = [sys.executable, "-m", "graphician", "--help"] if tool == "graphician" else [tool, "--help"]
            row = measure_command(command, query_dir / f"startup-{tool}-{repetition}.stdout")
            row.update(tool=tool, repetition=repetition)
            report["startup"].append(row)

    # Verify frozen input sources again after all commands, not just builds.
    for repetition in range(args.repetitions):
        for name, case in cases.items():
            for tool in TOOLS:
                root = workspace / f"trial-{repetition}" / name / tool / "source"
                if digest({path: (root / path).read_text() for path in case["files"]}) != digest(case["files"]):
                    raise RuntimeError("input source changed")
    for name, case in cases.items():
        report["summary"][name] = {}
        for tool in TOOLS:
            builds = [r for r in report["runs"] if r["case"] == name and r["tool"] == tool]
            measured = [r for r in report["queries"] if r["case"] == name and r["tool"] == tool]
            coverage = [{key: r[key] for key in ("symbol_covered", "symbol_total",
                        "logical_symbols_covered", "logical_symbols_total", "files_covered", "files_total",
                        "calls", "inheritance_covered", "inheritance_total", "labeled_direct_call_checks")}
                        for r in builds]
            if any(row != coverage[0] for row in coverage[1:]):
                raise RuntimeError("coverage changed across repeated builds")
            report["summary"][name][tool] = {
                "files": len(case["files"]), "source_bytes": sum(len(s.encode()) for s in case["files"].values()),
                "build_ms": distribution([r["build_wall_seconds"] * 1000 for r in builds]),
                "fresh_query_ms": distribution([r.get("total_wall_ms", r["wall_ms"]) for r in measured]),
                "fresh_query_peak_rss_mib": distribution([r["peak_rss_kib"] / 1024 for r in measured]),
                "coverage": coverage[0],
            }
    report["startup_summary_ms"] = {
        tool: distribution([r["wall_ms"] for r in report["startup"] if r["tool"] == tool])
        for tool in TOOLS}
    save()
    print(json.dumps({"startup": report["startup_summary_ms"], "summary": report["summary"]}, indent=2))


if __name__ == "__main__":
    main()
