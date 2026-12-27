"""Compare warm minimal_context retrieval on pinned development checkouts.

Run with the desired Graphician revision on PYTHONPATH. Pass a directory
containing one checkout per selected config and sibling <name>.db indexes.
Build each once with graphician --db <name>.db build <name>. Reuse the same
indexes, interpreter and native extension when comparing Python revisions.
"""
import argparse
import json
import math
import random
import statistics
import subprocess
import time
import tomllib
from pathlib import Path

from graphician.evaluation_retrieval import _relative, ranking_metrics
from graphician.interfaces.cli.response import _minimal_context
from graphician.persistence.store import GraphStore

CONFIGS = Path(__file__).resolve().parents[1] / "evaluate/configs"


def cases(config):
    symbols = set(config.get("required_symbols", []))
    for row in config["search_queries"]:
        names = row.get("relevant_symbols", [])
        symbols.update(names)
        files = set(row.get("relevant_files", []))
        files.update(name.split("::")[1] for name in names)
        if not files:
            raise ValueError(row)
        yield "question", row["query"], files

    # Keep collisions as multiple valid answers for the same prefix.
    prefixes = {}
    for symbol in sorted(symbols):
        name = symbol.split("::")[-1]
        prefix = name[:max(3, math.ceil(len(name) * 0.6))]
        if prefix.isidentifier() and prefix != name:
            prefixes.setdefault(prefix, set()).add(symbol)
    for prefix, labels in prefixes.items():
        yield "prefix", prefix, labels


# Classify by checkout layout independently of Graphician's ranking heuristic.
ROOTS = {
    "flask": ("src/", ("tests/", "examples/")),
    "ky": ("source/", ("test/", "test-d/")),
    "gson-context-development": ("gson/src/main/", ("gson/src/test/",)),
    "double-conversion": ("double-conversion/", ("test/",)),
}


def collision_rows(graph, repo, store):
    library, auxiliary = ROOTS[repo]
    names = {}
    for _, node in graph.nodes():
        if (node.kind.value not in {"function", "method", "class"}
                or not node.qualified_name.startswith("file::") or not node.name.isidentifier()
                or node.name.startswith("callback_") or not node.source_uri):
            continue
        if node.source_uri.startswith(library):
            group = "library"
        elif node.source_uri.startswith(auxiliary):
            group = "test_or_example"
        else:
            continue
        names.setdefault(node.name, {})[node.qualified_name] = group
    for name, targets in sorted(names.items()):
        if len(set(targets.values())) != 2:
            continue
        result = _minimal_context(graph, {"target": name, "mode": "review", "token_budget": 2000},
                                  store=store)
        first = result.get("target")
        yield dict(repo=repo, name=name, target=first, group=targets.get(first, "other"))


def owner_rows(graph, repo, config, store):
    """Probe labeled methods with competing definitions of the same name."""
    symbols = set(config.get("required_symbols", []))
    for row in config["search_queries"]:
        symbols.update(row.get("relevant_symbols", []))
    for symbol in sorted(symbols):
        parts = symbol.split("::")
        if len(parts) < 4:
            continue
        owner, name = parts[-2:]
        definitions = [node for nid in graph.find_by_name(name)
                       if (node := graph.node(nid)) and node.qualified_name.startswith("file::")
                       and node.kind.value in {"method", "function"}]
        if len(definitions) < 2:
            continue
        for query in (name, f"{owner}.{name}", f"{owner}::{name}"):
            result = _minimal_context(graph, {"target": query, "max_hops": 0}, store=store)
            yield dict(repo=repo, expected=symbol, query=query, target=result.get("target"),
                       candidates=result.get("candidates", []), error=result.get("error"))


def caller_rows(graph, repo, config, store):
    """Use positive call labels independent of extracted graph edges."""
    for case in config.get("call_checks", []):
        if not case.get("expected", True):
            continue
        expected = case["callee"]
        name = expected.split("::")[-1]
        params = {"target": name, "max_hops": 0}
        bare = _minimal_context(graph, params, store=store)
        nearby = _minimal_context(graph, dict(params, context_symbol=case["caller"]), store=store)
        yield dict(repo=repo, caller=case["caller"], expected=expected, bare=bare.get("target"),
                   contextual=nearby.get("target"), reason=nearby.get("context_reason"),
                   error=nearby.get("error"))


def measure(directory, repo, repeats, collisions=None, owners=None, callers=None):
    root = (directory / repo).resolve()
    config = tomllib.loads((CONFIGS / f"{repo}.toml").read_text())
    sha = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    if sha != config["commit"]:
        raise ValueError(f"{repo} does not match the pinned revision")
    db = directory / f"{repo}.db"
    if not db.is_file():
        raise FileNotFoundError(db)
    rows = []
    with GraphStore(db) as store:
        graph = store.load_graph()
        for kind, query, labels in cases(config):
            rows.append(dict(repo=repo, kind=kind, query=query, labels=sorted(labels), ms=[]))
        rng = random.Random(42)
        for iteration in range(repeats + 1):
            for row in rng.sample(rows, len(rows)):
                params = {"target": row["query"], "mode": "review", "token_budget": 2000}
                start = time.perf_counter_ns()
                result = _minimal_context(graph, params, store=store)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if iteration:
                    row["ms"].append(round(elapsed, 4))
                nodes = result["nodes"]
                if row["kind"] == "question":
                    ranked = [_relative(root, n["source_uri"]) for n in nodes if n["source_uri"]]
                else:
                    ranked = [n["qualified_name"].replace(f"{root}/", "") for n in nodes]
                top = list(dict.fromkeys(ranked))[:5]
                if iteration and top != row["top5"]:
                    raise ValueError(f"unstable ranking for {row['query']}")
                scores = ranking_metrics(top, set(row["labels"]))
                row.update(top5=top, tokens=result["used_tokens"],
                           hit1=int(scores["reciprocal_rank"] == 1),
                           recall5=scores["recall_at_5"], precision5=scores["precision_at_5"])
        if callers is not None:
            callers.extend(caller_rows(graph, repo, config, store))
        if owners is not None:
            owners.extend(owner_rows(graph, repo, config, store))
        if collisions is not None:
            collisions.extend(collision_rows(graph, repo, store))
    return sha, rows


def summary(rows):
    samples = sorted(t for row in rows for t in row["ms"])
    means = {key: round(statistics.mean(row[key] for row in rows), 4)
             for key in ("hit1", "recall5", "precision5", "tokens")}
    return dict(count=len(rows), **means, median_ms=statistics.median(samples),
                p95_ms=samples[math.ceil(len(samples) * .95) - 1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--suite", choices=("original", "independent"), default="original")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    commits, rows = {}, []
    repos = ("requests", "click", "express") if args.suite == "original" else (
        "flask", "ky", "gson-context-development", "double-conversion",
    )
    collisions = [] if args.suite == "independent" else None
    owners, callers = [], []
    for repo in repos:
        commits[repo], measured = measure(args.directory, repo, args.repeats, collisions, owners, callers)
        rows.extend(measured)
    totals = {kind: summary([r for r in rows if r["kind"] == kind])
              for kind in ("question", "prefix")}
    print(json.dumps(dict(commits=commits, summary=totals, rows=rows, collisions=collisions, owners=owners, callers=callers), indent=2))
