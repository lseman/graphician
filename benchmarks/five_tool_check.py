"""Compare five real tools on frozen sources; preserve failures and native facts.

CLI outputs differ. Timings measure orientation-command cost, not equal task
quality. Memory is Linux largest waited child RSS, not process-tree RSS.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import statistics
import subprocess
import sys
from pathlib import Path

from benchmarks.alternatives_corpus import corpus
from benchmarks.compare_alternatives import (
    digest,
    normalize_path,
    python_gold,
    read_graph,
    real_case,
    score,
)
from benchmarks.competitive_check import distribution

TOOLS = ("graphician", "codegraph", "graphify", "cbm", "gitnexus")
QUERIES = {
    "controlled": ["py_root", "ts_root", "GoRoot"],
    "requests": ["rebuild_auth", "merge_environment_settings", "raise_for_status"],
    "ky": ["normalizeRetryOptions", "cloneDeep", "mergeHeaders"],
    "stdlib_python": ["create_task", "urlopen", "message_from_string"],
}


def bytes_under(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())


def measure(command, artifact, environment, cwd=None):
    """Fresh wrapper resets resource counters; wrapper startup is excluded."""
    wrapper = (
        "import json,resource,subprocess,sys,time; from pathlib import Path; "
        "start=time.perf_counter(); result=subprocess.run(sys.argv[2:]); "
        "Path(sys.argv[1]).write_text(json.dumps({'wall_ms':(time.perf_counter()-start)*1000,"
        "'peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,"
        "'returncode':result.returncode})); sys.exit(result.returncode)"
    )
    measurement = artifact.with_suffix(".measurement.json")
    try:
        with artifact.open("w") as out, artifact.with_suffix(".stderr").open("w") as err:
            result = subprocess.run([sys.executable, "-c", wrapper, str(measurement), *command],
                                    env=environment, cwd=cwd, stdout=out, stderr=err, timeout=300)
        return {"command": command, "cwd": str(cwd) if cwd else None,
                "status": "ok" if result.returncode == 0 else "failed",
                **json.loads(measurement.read_text()), "stdout": str(artifact)}
    except subprocess.TimeoutExpired:
        return {"command": command, "status": "timeout", "stdout": str(artifact)}


def native_facts(tool, root, output, args):
    if tool in TOOLS[:3]:
        return read_graph(tool, root, output)
    if tool == "cbm":
        with sqlite3.connect(output / "cache" / "bench.db") as c:
            c.row_factory = sqlite3.Row
            nodes = [{"id": str(n["id"]), "name": n["name"],
                      "path": normalize_path(n["file_path"], root), "line": n["start_line"],
                      "kind": n["label"].lower(), "qualified_name": n["qualified_name"]}
                     for n in c.execute("SELECT * FROM nodes")]
            edges = [{"source": str(e["source_id"]), "target": str(e["target_id"]),
                      "kind": {"INHERITS": "inherits", "EXTENDS": "inherits"}.get(e["type"], e["type"].lower())}
                     for e in c.execute("SELECT * FROM edges")]
        return {"nodes": nodes, "edges": edges}
    raw_file = output.parent / "native-facts.json"
    with raw_file.open("w") as out:
        subprocess.run([args.node, str(Path(__file__).with_name("export_gitnexus.mjs")),
                        str(args.gitnexus_package), str(output / "gitnexus/lbug")],
                       check=True, stdout=out, timeout=120)
    raw = json.loads(raw_file.read_text())
    return normalize_gitnexus(raw, root)


def normalize_gitnexus(raw, root):
    """GitNexus native locations are zero-based, unlike the other adapters."""
    return {"nodes": [{"id": n["id"], "name": n.get("name") or "",
                       "path": normalize_path(n.get("filePath"), root),
                       "line": n["startLine"] + 1 if n.get("startLine") is not None else None,
                       "kind": n["_label"].lower()}
                      for n in raw["nodes"] if "id" in n],
            "edges": [{**e, "kind": {"EXTENDS": "inherits", "INHERITS": "inherits"}.get(e["kind"], e["kind"].lower())}
                      for e in raw["edges"]]}


def commands(tool, root, output, name, args, query=None):
    if tool == "graphician":
        base = [sys.executable, "-m", "graphician", "--db", str(output / "graphician.db")]
        return base + (["search", query, "--limit", "10"] if query else ["build", str(root)])
    if tool == "codegraph":
        return ([args.codegraph, "query", query, "--path", str(root), "--json", "--limit", "10"]
                if query else [args.codegraph, "init", "--yes", str(root)])
    if tool == "graphify":
        return ([args.graphify, "query", query, "--graph", str(output / "graphify-out/graph.json"), "--budget", "2000"]
                if query else [args.graphify, "extract", str(root), "--code-only", "--no-cluster",
                               "--out", str(output), "--max-workers", "1"])
    if tool == "cbm":
        return ([args.cbm, "cli", "search_graph", "--project", "bench", "--query", query,
                 "--limit", "10", "--format", "json"] if query else
                [args.cbm, "cli", "index_repository", "--repo-path", str(root), "--name", "bench"])
    base = [args.node, str(args.gitnexus_package / "dist/cli/index.js")]
    return ([*base, "query", query, "-r", name, "--limit", "10"] if query else
            [*base, "analyze", str(root), "--index-only", "--workers", "1", "--name", name])


def query_status(tool, row):
    if row["status"] != "ok":
        return
    text = Path(row["stdout"]).read_text()
    if tool == "gitnexus":
        data = json.loads(text[text.index("{"):])
        row["search_available"] = "FTS" not in data.get("warning", "")
        row["result_count"] = sum(len(data.get(key, [])) for key in ("definitions", "processes", "process_symbols"))
        row["warning"] = data.get("warning")
    elif tool == "cbm":
        data = json.loads(text)
        row["result_count"] = data.get("count", data.get("returned", 0))
    elif tool == "graphician":
        row["result_count"] = len(json.loads(text)["results"])
    elif tool == "codegraph":
        row["result_count"] = len(json.loads(text))
    else:
        row["result_count"] = len(re.findall(r"^NODE ", text, re.MULTILINE))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace", type=Path, required=True)
    p.add_argument("--requests", type=Path, required=True)
    p.add_argument("--ky", type=Path, required=True)
    p.add_argument("--stdlib-manifest", type=Path, required=True)
    p.add_argument("--codegraph", required=True)
    p.add_argument("--graphify", required=True)
    p.add_argument("--cbm", required=True)
    p.add_argument("--node", required=True)
    p.add_argument("--gitnexus-package", type=Path, required=True)
    p.add_argument("--repetitions", type=int, default=3)
    p.add_argument("--rescore", action="store_true", help="Repair fact exports and rescore existing measurements")
    args = p.parse_args()
    if args.repetitions < 1:
        p.error("repetitions must be positive")
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=args.rescore)
    controlled = corpus()
    for symbol in controlled["symbols"]:
        symbol["kind"] = "class" if symbol["name"].endswith(("Base", "Child", "Bench")) else "function"
    configs = Path(__file__).resolve().parents[1] / "evaluate/configs"
    cases = {"controlled": controlled,
             "requests": real_case("requests", args.requests, configs),
             "ky": real_case("ky", args.ky, configs),
             "stdlib_python": json.loads(args.stdlib_manifest.read_text())["stdlib_python"]}
    # Recompute AST gold independently of each tool's output.
    cases["stdlib_python"]["symbols"] = python_gold(cases["stdlib_python"]["files"])
    (workspace / "manifest.json").write_text(json.dumps(cases, indent=2))
    report = {"configuration": {k: str(v) for k, v in vars(args).items()},
              "python": sys.version, "runs": [], "queries": [], "summary": {}}
    package = Path(__file__).resolve().parents[1] / "src/graphician"
    report["graphician_source_sha256"] = digest({
        path.relative_to(package).as_posix(): path.read_text()
        for path in sorted(package.rglob("*.py"))
    })
    for name, command in {
        "codegraph": [args.codegraph, "--version"], "graphify": [args.graphify, "--version"],
        "cbm": [args.cbm, "--version"],
        "gitnexus": [args.node, str(args.gitnexus_package / "dist/cli/index.js"), "--version"],
    }.items():
        report[name + "_version"] = subprocess.check_output(command, text=True).strip()
    def save():
        (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.rescore:
        report = json.loads((workspace / "report.json").read_text())
        for row in report["runs"]:
            run = workspace / f"trial-{row['repetition']}" / row["case"] / row["tool"]
            output = run / "output"
            if row.get("facts_error"):
                facts = native_facts(row["tool"], run / "source", output, args)
                (run / "normalized.json").write_text(json.dumps(facts))
                row.update(score(facts, cases[row["case"]]))
                row.update(raw_nodes=len(facts["nodes"]), raw_edges=len(facts["edges"]))
                row.pop("facts_error")
            paths = [output]
            if row["tool"] == "codegraph":
                paths.append(run / "source/.codegraph")
            # Earlier exports lived inside output; benchmark-created fact dumps
            # are not part of any tool's native index footprint.
            row["artifact_bytes"] = sum(bytes_under(path) for path in paths)
            legacy_dump = output / "native-facts.json"
            if legacy_dump.exists():
                row["artifact_bytes"] -= legacy_dump.stat().st_size
        report["rescore_note"] = "Re-exported initial stdlib GitNexus facts with a larger adapter buffer; excluded adapter dumps from native footprint. Timings unchanged."
    environments = {}
    for repetition in range(0 if args.rescore else args.repetitions):
        order = TOOLS[repetition % len(TOOLS):] + TOOLS[:repetition % len(TOOLS)]
        for case_name, case in cases.items():
            for tool in order:
                run = workspace / f"trial-{repetition}" / case_name / tool
                root, output = run / "source", run / "output"
                root.mkdir(parents=True)
                output.mkdir()
                for name, source in case["files"].items():
                    path = root / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(source)
                (root / ".gitignore").write_text(".codegraph/\n.gitnexus/\ngraphify-out/\n")
                for cmd in (["git", "init", "-q", str(root)], ["git", "-C", str(root), "add", "."],
                            ["git", "-C", str(root), "-c", "user.name=Benchmark", "-c", "user.email=benchmark@localhost",
                             "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Frozen benchmark input"]):
                    subprocess.run(cmd, check=True, capture_output=True)
                name = f"bench-{case_name}-{repetition}"
                env = {**os.environ, "GRAPHICIAN_WORKERS": "1", "CBM_CACHE_DIR": str(output / "cache"),
                       "GITNEXUS_HOME": str(workspace / "gitnexus-home"),
                       "GITNEXUS_STORAGE_PATH": str(output / "gitnexus")}
                environments[(repetition, case_name, tool)] = env
                row = measure(commands(tool, root, output, name, args), run / "build.stdout", env)
                row.update(tool=tool, case=case_name, repetition=repetition,
                           source_sha256=digest(case["files"]))
                if row["status"] == "ok":
                    try:
                        facts = native_facts(tool, root, output, args)
                        (run / "normalized.json").write_text(json.dumps(facts))
                        row.update(score(facts, case))
                        row.update(raw_nodes=len(facts["nodes"]), raw_edges=len(facts["edges"]))
                    except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.SubprocessError) as error:
                        row["facts_error"] = str(error)
                    paths = [output]
                    if tool == "codegraph":
                        paths.append(root / ".codegraph")
                    row["artifact_bytes"] = sum(bytes_under(path) for path in paths)
                report["runs"].append(row)
                save()
                print(json.dumps({k: row.get(k) for k in ("tool", "case", "repetition", "status", "wall_ms", "symbol_covered", "symbol_total", "facts_error")}), flush=True)
    # Query trial zero indexes repeatedly, rotating tool order.
    for repetition in range(0 if args.rescore else args.repetitions):
        order = TOOLS[repetition % len(TOOLS):] + TOOLS[:repetition % len(TOOLS)]
        for case_name in cases:
            for query in QUERIES[case_name]:
                for tool in order:
                    build = next(r for r in report["runs"] if r["case"] == case_name and r["tool"] == tool and r["repetition"] == 0)
                    if build["status"] != "ok":
                        continue
                    run = workspace / "trial-0" / case_name / tool
                    name = f"bench-{case_name}-0"
                    env = environments[(0, case_name, tool)]
                    artifact = run / f"query-{query}-{repetition}.stdout"
                    row = measure(commands(tool, run / "source", run / "output", name, args, query), artifact, env)
                    # Graphify explicitly refuses ambiguous names; retain that cost
                    # and the qualified retry, without counting refusal as success.
                    if tool == "graphify" and row.get("returncode") == 3:
                        relative = {"create_task": "asyncio/tasks.py", "urlopen": "urllib/request.py",
                                    "message_from_string": "email/__init__.py"}.get(query)
                        if relative:
                            retry = measure(commands(tool, run / "source", run / "output", name, args,
                                                     f"{relative}::.{query}()"),
                                            artifact.with_name(artifact.stem + "-qualified.stdout"), env)
                            retry["ambiguous_attempt"] = row
                            retry["wall_ms"] += row["wall_ms"]
                            retry["peak_rss_kib"] = max(row["peak_rss_kib"], retry["peak_rss_kib"])
                            row = retry
                    row.update(tool=tool, case=case_name, query=query, repetition=repetition)
                    try:
                        query_status(tool, row)
                    except (ValueError, KeyError) as error:
                        row["parse_error"] = str(error)
                    report["queries"].append(row)
                    save()
    for case_name, case in cases.items():
        report["summary"][case_name] = {}
        for tool in TOOLS:
            rows = [r for r in report["runs"] if r["tool"] == tool and r["case"] == case_name]
            queries = [r for r in report["queries"] if r["tool"] == tool and r["case"] == case_name]
            good = [r for r in rows if r["status"] == "ok"]
            usable = [r for r in queries if r["status"] == "ok" and r.get("search_available", True)]
            report["summary"][case_name][tool] = {
                "build_ms": distribution([r["wall_ms"] for r in good]) if good else None,
                "build_peak_rss_mib": statistics.median(r["peak_rss_kib"] / 1024 for r in good) if good else None,
                "query_ms": distribution([r["wall_ms"] for r in usable]) if usable else None,
                "query_peak_rss_mib": statistics.median(r["peak_rss_kib"] / 1024 for r in usable) if usable else None,
                "artifact_mib": statistics.median(r["artifact_bytes"] / 2**20 for r in good) if good else None,
                "query_usable": len(usable), "query_attempts": len(queries),
                "coverage": [{k: r.get(k) for k in ("symbol_covered", "symbol_total", "calls", "inheritance_covered",
                                                       "inheritance_total", "labeled_direct_call_checks", "facts_error")}
                             for r in rows],
            }
            coverage = report["summary"][case_name][tool]["coverage"]
            if any(row != coverage[0] for row in coverage[1:]):
                raise RuntimeError(f"coverage changed across repeated builds: {case_name}/{tool}")
            for repetition in range(args.repetitions):
                root = workspace / f"trial-{repetition}" / case_name / tool / "source"
                if digest({name: (root / name).read_text() for name in case["files"]}) != digest(case["files"]):
                    raise RuntimeError("tool modified frozen input")
    report["all_input_hashes_verified"] = True
    save()
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
