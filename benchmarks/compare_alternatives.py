"""Run actual Graphician, CodeGraph and Graphify executables on identical inputs.

Writes per-tool logs, native graph artifacts, normalized facts, frozen ground
truth and a scored JSON report. Does not modify any tool's extraction behavior.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sqlite3
import statistics
import subprocess
import sys
import time
import tomllib
from collections import defaultdict
from pathlib import Path
from typing import Any

if __package__:
    from .alternatives_corpus import corpus
else:
    from alternatives_corpus import corpus

TOOLS = ("graphician", "codegraph", "graphify")
INHERITANCE = {"extends": "inherits", "inherits": "inherits"}


def digest(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def python_gold(files: dict[str, str]) -> list[dict]:
    result = []
    for path, source in files.items():
        if not path.endswith(".py"):
            continue

        def walk(node, scope=(), source_path=path):
            next_scope = scope
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                next_scope = (*scope, node.name)
                first = min([node.lineno, *[d.lineno for d in node.decorator_list]])
                logical_id = "file::" + source_path + "::" + "::".join(next_scope)
                result.append({"id": logical_id, "logical_id": logical_id,
                               "path": source_path, "name": node.name, "line": node.lineno,
                               "first_line": first, "language": "python", "group": "real",
                               "overload": any(ast.unparse(d).split(".")[-1] == "overload" for d in node.decorator_list),
                               "kind": "class" if isinstance(node, ast.ClassDef) else "function"})
            for child in ast.iter_child_nodes(node):
                walk(child, next_scope)

        walk(ast.parse(source))
    declarations = defaultdict(list)
    for symbol in result:
        declarations[symbol["logical_id"]].append(symbol)
    for entries in declarations.values():
        if len(entries) > 1:
            for symbol in entries[:-1]:
                symbol["id"] += "@" + str(symbol["line"])
    return result


def python_dispatch_case() -> dict:
    """Closed function pairs including ambiguous names and unrelated library methods."""
    files = {
        "left.py": """def render():
    return 'left'

class Left:
    def save(self):
        return render()

    def persist(self):
        return self.save()
""",
        "right.py": """def render():
    return 'right'

class Right:
    def save(self):
        return render()

    def persist(self):
        return self.save()
""",
        "app.py": """import left
import right as other
from left import render as draw
from right import Right

def by_alias():
    return draw()

def by_module():
    return left.render()

def by_module_alias():
    return other.render()

def by_type(item: Right):
    return item.save()

def by_assignment():
    item = left.Left()
    return item.save()

def get(key):
    return key

def external():
    return {}.get('key')

def shadow(draw):
    return draw()
""",
    }
    # A parameter call has no statically known project target. Do not link it
    # to the shadowed import. Constructors are excluded by the common scorer.
    pairs = [
        ("left::Left::persist", "left::Left::save"),
        ("right::Right::persist", "right::Right::save"),
        ("left::Left::save", "left::render"),
        ("right::Right::save", "right::render"),
        ("app::by_alias", "left::render"),
        ("app::by_module", "left::render"),
        ("app::by_module_alias", "right::render"),
        ("app::by_type", "right::Right::save"),
        ("app::by_assignment", "left::Left::save"),
    ]

    def symbol(name: str) -> str:
        return "file::" + name.replace("::", ".py::", 1)

    edges = [{"source": symbol(a), "target": symbol(b), "kind": "calls"} for a, b in pairs]
    return {"files": files, "symbols": python_gold(files), "edges": edges, "closed_call_universe": True}


def real_case(name: str, root: Path, configs: Path) -> dict:
    config = tomllib.loads((configs / f"{name}.toml").read_text())
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if commit != config["commit"]:
        raise ValueError(f"{name}: checkout differs from frozen config")
    prefix, suffix = ("src/requests", ".py") if name == "requests" else ("source", ".ts")
    files = {p.relative_to(root).as_posix(): p.read_text()
             for p in sorted((root / prefix).rglob("*")) if p.is_file() and p.suffix == suffix}
    if name == "requests":
        symbols = python_gold(files)
    else:
        # These labels were source-verified and frozen by the existing pilot.
        # This is a labeled subset of Ky, not all TypeScript definitions.
        names = {qname for row in config.get("search_queries", []) for qname in row.get("relevant_symbols", [])}
        names.update(row[endpoint] for row in config.get("call_checks", []) for endpoint in ("caller", "callee"))
        symbols = []
        for qname in sorted(names):
            path, *scope = qname.removeprefix("file::").split("::")
            if not scope:
                symbols.append({"id": qname, "path": path, "name": Path(path).name,
                                "line": 1, "kind": "file", "language": "typescript", "group": "real"})
                continue
            name_part = scope[-1]
            pattern = re.compile(r"\b(?:const|function|static)\s+" + re.escape(name_part) + r"\b")
            lines = [i for i, line in enumerate(files[path].splitlines(), 1) if pattern.search(line)]
            if len(lines) != 1:
                raise ValueError((qname, lines))
            symbols.append({"id": qname, "path": path, "name": name_part,
                            "line": lines[0], "kind": "function", "language": "typescript", "group": "real"})
    return {"files": files, "symbols": symbols, "edges": [], "commit": commit,
            "call_checks": config.get("call_checks", []), "closed_call_universe": False,
            "description": config["evaluation_note"]}


def normalize_path(value, root: Path) -> str:
    if not value:
        return ""
    path = Path(str(value).replace("\\", "/"))
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError:
            return ""
    return path.as_posix().removeprefix("./")


def read_graph(tool: str, root: Path, output: Path) -> dict:
    nodes, edges = [], []
    if tool == "graphify":
        raw = json.loads((output / "graphify-out/graph.json").read_text())
        for node in raw["nodes"]:
            path = normalize_path(node.get("source_file"), root)
            label = node.get("label", "")
            line = re.search(r"L(\d+)", str(node.get("source_location", "")))
            name = label.split("(", 1)[0].rsplit("::", 1)[-1].rsplit(".", 1)[-1]
            is_file = label == Path(path).name or label == path
            nodes.append({"id": str(node["id"]), "path": path,
                          "name": Path(path).name if is_file else name,
                          "line": int(line[1]) if line else None,
                          "kind": "file" if is_file else "symbol", "raw_label": label})
        edges = [{"source": str(e["source"]), "target": str(e["target"]),
                  "kind": INHERITANCE.get(e.get("relation"), e.get("relation"))}
                 for e in raw.get("edges", raw.get("links", []))]
    else:
        database = output / "graphician.db" if tool == "graphician" else root / ".codegraph/codegraph.db"
        with sqlite3.connect(database) as connection:
            connection.row_factory = sqlite3.Row
            for row in connection.execute("SELECT * FROM nodes"):
                node = dict(row)
                nodes.append({"id": str(node["id"]),
                              "path": normalize_path(node.get("source_uri") if tool == "graphician" else node.get("file_path"), root),
                              "name": Path(normalize_path(node.get("source_uri") if tool == "graphician" else node.get("file_path"), root)).name if node["kind"] == "file" else node["name"],
                              "line": node.get("line_start") if tool == "graphician" else node.get("start_line"),
                              "kind": node["kind"], "qualified_name": node["qualified_name"]})
            for row in connection.execute("SELECT * FROM edges"):
                edge = dict(row)
                source, target = (edge["src_id"], edge["dst_id"]) if tool == "graphician" else (edge["source"], edge["target"])
                edges.append({"source": str(source), "target": str(target),
                              "kind": INHERITANCE.get(edge["kind"], edge["kind"])})
    return {"nodes": nodes, "edges": edges}


def score(graph: dict, case: dict) -> dict:
    gold = {symbol["id"]: symbol for symbol in case["symbols"]}
    if len(gold) != len(case["symbols"]):
        raise ValueError("gold symbol identities must be unique; keep overloads separate")
    by_name = defaultdict(list)
    for symbol in gold.values():
        by_name[(symbol["path"], symbol["name"])].append(symbol)
    mapping, matched = {}, set()
    for node in graph["nodes"]:
        possible = [s for s in by_name[(node["path"], node["name"]) ]
                    if (s.get("kind") == "file" and node["kind"] == "file")
                    or (node["line"] is not None and s.get("first_line", s["line"]) <= node["line"] <= s["line"])]
        if len(possible) == 1:
            mapping[node["id"]] = possible[0]["id"]
            matched.add(possible[0]["id"])
    def logical(symbol_id):
        return gold[symbol_id].get("logical_id", symbol_id)

    predicted = {(logical(mapping[e["source"]]), logical(mapping[e["target"]]), e["kind"])
                 for e in graph["edges"] if e["source"] in mapping and e["target"] in mapping}
    expected = {(e["source"], e["target"], e["kind"]) for e in case["edges"]}
    # Only function-to-function calls are a closed universe in the fixture.
    # Constructors, implicit base initialization and external calls are excluded.
    function_ids = {key for key, s in gold.items() if s.get("kind") == "function"}
    predicted_calls = {e for e in predicted if e[2] == "calls" and e[0] in function_ids and e[1] in function_ids}
    expected_calls = {e for e in expected if e[2] == "calls"}
    expected_inheritance = {e for e in expected if e[2] == "inherits"}
    symbols = {key for key, s in gold.items() if s.get("kind") != "file"}
    logical_symbols = {logical(key) for key in symbols}
    logical_matched = {logical(key) for key in symbols & matched}
    groups = {}
    for field in ("language", "group"):
        values = sorted({s[field] for s in gold.values()})
        groups[field] = {value: {"covered": sum(key in matched for key in symbols if gold[key][field] == value),
                                 "total": sum(gold[key][field] == value for key in symbols)} for value in values}
    checks = [{**check, "found": (check["caller"], check["callee"], "calls") in predicted}
              for check in case.get("call_checks", [])]
    direct_checks = [check for check in checks if gold.get(check["caller"], {}).get("kind") != "file"]
    positives = [check for check in direct_checks if check.get("expected", True)]
    negatives = [check for check in direct_checks if not check.get("expected", True)]
    return {"symbol_covered": len(symbols & matched), "symbol_total": len(symbols),
            "symbol_recall": len(symbols & matched) / len(symbols) if symbols else None,
            "logical_symbols_covered": len(logical_matched), "logical_symbols_total": len(logical_symbols),
            "files_covered": len(set(case["files"]) & {n["path"] for n in graph["nodes"] if n["kind"] == "file"}),
            "files_total": len(case["files"]), "breakdown": groups,
            "calls": ({"true_positive": len(predicted_calls & expected_calls),
                       "false_positive": len(predicted_calls - expected_calls),
                       "false_negative": len(expected_calls - predicted_calls)} if case["closed_call_universe"] else None),
            "inheritance_covered": len(predicted & expected_inheritance),
            "inheritance_total": len(expected_inheritance),
            "call_checks": checks,
            "labeled_direct_call_checks": {
                "positive_total": len(positives), "recovered_positive": sum(check["found"] for check in positives),
                "negative_total": len(negatives), "false_positive": sum(check["found"] for check in negatives),
                "note": "Labeled direct function-call pairs only. Module initializer owner representations are reported separately, not penalized here.",
            },
            "missing_symbols": sorted(symbols - matched),
            "missing_logical_symbols": sorted(logical_symbols - logical_matched),
            "missing_edges": sorted(expected - predicted),
            "unexpected_labeled_calls": sorted(predicted_calls - expected_calls) if case["closed_call_universe"] else None,
            "unmatched_node_examples": [n for n in graph["nodes"] if n["id"] not in mapping and n["kind"] != "file"][:30]}


def query_timings(tool: str, case_name: str, root: Path, output: Path, run: Path) -> dict:
    """Cold CLI orientation latency; output contracts differ across products."""
    names = {"controlled": ["py_root", "ts_root", "GoRoot"],
             "requests": ["rebuild_auth", "merge_environment_settings", "raise_for_status"],
             "ky": ["normalizeRetryOptions", "cloneDeep", "mergeHeaders"]}[case_name]
    samples, commands = [], []
    for name in names:
        command = {
            "graphician": [sys.executable, "-m", "graphician", "--db", str(output / "graphician.db"), "search", name, "--limit", "10"],
            "codegraph": ["codegraph", "query", name, "--path", str(root), "--json", "--limit", "10"],
            "graphify": ["graphify", "query", name, "--graph", str(output / "graphify-out/graph.json"), "--budget", "2000"],
        }[tool]
        commands.append(command)
        for iteration in range(3):
            started = time.perf_counter()
            completed = subprocess.run(command, capture_output=True, text=True, timeout=30)
            samples.append((time.perf_counter() - started) * 1000)
            if completed.returncode:
                raise RuntimeError(f"query failed: {command}: {completed.stderr}")
            if iteration == 0:
                (run / f"query-{name}.log").write_text(completed.stdout)
    return {"median_ms": statistics.median(samples), "samples_ms": samples, "commands": commands,
            "note": "Fresh CLI processes; includes startup. Graphify returns a BFS subgraph; others return search hits. Not equivalent output or warm-server latency."}


def run_tool(tool: str, case_name: str, case: dict, workspace: Path, *, measure_queries: bool = False) -> dict:
    run = workspace / case_name / tool
    root, output = run / "source", run / "output"
    if run.exists():
        raise FileExistsError(f"Refusing to reuse an existing tool run: {run}")
    root.mkdir(parents=True)
    output.mkdir()
    for name, text in case["files"].items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (root / ".gitignore").write_text(".codegraph/\ngraphify-out/\n")
    commands = {
        "graphician": [sys.executable, "-m", "graphician", "--db", str(output / "graphician.db"), "build", str(root)],
        "codegraph": ["codegraph", "init", "--yes", str(root)],
        "graphify": ["graphify", "extract", str(root), "--code-only", "--no-cluster", "--out", str(output), "--max-workers", "1"],
    }
    import os

    environment = {**os.environ, "GRAPHICIAN_WORKERS": "1"}
    command = commands[tool]
    started = time.perf_counter()
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=180, env=environment)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"tool": tool, "case": case_name, "status": "failed", "error": str(error), "command": command}
    elapsed = time.perf_counter() - started
    (run / "stdout.log").write_text(completed.stdout)
    (run / "stderr.log").write_text(completed.stderr)
    if completed.returncode:
        return {"tool": tool, "case": case_name, "status": "failed", "returncode": completed.returncode,
                "error": completed.stderr[-2000:], "command": command}
    if digest({name: (root / name).read_text() for name in case["files"]}) != digest(case["files"]):
        raise RuntimeError("tool modified benchmark input source")
    graph = read_graph(tool, root, output)
    (run / "normalized.json").write_text(json.dumps(graph, indent=2) + "\n")
    result = {"tool": tool, "case": case_name, "status": "ok", "command": command,
            "build_wall_seconds": elapsed, "raw_nodes": len(graph["nodes"]), "raw_edges": len(graph["edges"]),
            "source_sha256": digest(case["files"]), **score(graph, case)}
    if measure_queries:
        result["cold_cli_queries"] = query_timings(tool, case_name, root, output, run)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--python-dispatch", action="store_true", help="Include ambiguous Python call targets")
    parser.add_argument("--requests", type=Path)
    parser.add_argument("--ky", type=Path)
    parser.add_argument("--measure-queries", action="store_true")
    parser.add_argument("--rescore", action="store_true", help="Rescore saved native artifacts without rebuilding or changing frozen inputs")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any]
    if args.rescore:
        manifest = json.loads((workspace / "manifest.json").read_text())
        report = json.loads((workspace / "report.json").read_text())
        for row in report["runs"]:
            if row["status"] != "ok":
                continue
            run = workspace / row["case"] / row["tool"]
            case = manifest[row["case"]]
            if digest({name: (run / "source" / name).read_text() for name in case["files"]}) != row["source_sha256"]:
                raise ValueError("saved source no longer matches measured corpus")
            graph = read_graph(row["tool"], run / "source", run / "output")
            row.update(score(graph, case))
        report["scorer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Rescored unchanged native artifacts and verified all input hashes")
        return
    controlled = corpus()
    for symbol in controlled["symbols"]:
        symbol["kind"] = "class" if symbol["name"].endswith(("Base", "Child", "Bench")) else "function"
    cases = {"controlled": controlled}
    if args.python_dispatch:
        cases["python_dispatch"] = python_dispatch_case()
    configs = Path(__file__).resolve().parents[1] / "evaluate/configs"
    for name in ("requests", "ky"):
        root = getattr(args, name)
        if root:
            cases[name] = real_case(name, root.resolve(), configs)
    # Freeze the complete source and oracle before invoking any indexer.
    (workspace / "manifest.json").write_text(json.dumps(cases, indent=2) + "\n")
    from graphician.extraction.fingerprint import extraction_fingerprint

    project = Path(__file__).resolve().parents[1]
    versions = {"python": sys.version, "graphician_source": str(project),
                "graphician_commit": subprocess.check_output(["git", "-C", str(project), "rev-parse", "HEAD"], text=True).strip(),
                "graphician_extraction_fingerprint": extraction_fingerprint()}
    for tool in ("codegraph", "graphify"):
        versions[tool] = subprocess.check_output([tool, "--version"], text=True).strip()
    report = {"versions": versions, "methodology": "Frozen source/labels; actual executables; no LLM enrichment; development cases",
              "scorer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "runs": [], "not_run": {"codebase-memory-mcp": "No installed executable; not scored as zero coverage"}}
    for name, case in cases.items():
        for tool in TOOLS:
            row = run_tool(tool, name, case, workspace, measure_queries=args.measure_queries)
            report["runs"].append(row)
            (workspace / "report.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps({key: row.get(key) for key in ("tool", "case", "status", "symbol_covered", "symbol_total", "calls", "build_wall_seconds")}), flush=True)


if __name__ == "__main__":
    main()
