"""Measure fresh processes over an existing Graphician database on Linux.

Set PYTHONPATH to the desired src directory. Use a disposable copy because
preparing the search projection may update derived tables. The OS cache stays warm.
"""
import argparse
import hashlib
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path


def load(database, verify):
    from graphician.persistence.store import GraphStore

    start = time.perf_counter_ns()
    with GraphStore(database) as store:
        graph = store.load_graph()
        elapsed = (time.perf_counter_ns() - start) / 1e6
        peak = next(int(line.split()[1]) for line in Path("/proc/self/status").read_text().splitlines()
                    if line.startswith("VmHWM:"))
        result = dict(nodes=graph.node_count(), edges=graph.edge_count(), ms=elapsed, peak_kib=peak)
        if verify:
            digest = hashlib.sha256()
            for nid, node in graph.nodes():
                digest.update(json.dumps([nid.value, vars(node)], sort_keys=True).encode())
            for eid, source, target, edge in graph.edge_records():
                digest.update(json.dumps([eid, source, target, edge.kind, edge.confidence,
                                          edge.properties, edge.valid_from, edge.valid_to],
                                         sort_keys=True).encode())
            result["digest"] = digest.hexdigest()
        return result


def benchmark(database, target, repeats, verify):
    from graphician.persistence.store import GraphStore

    with GraphStore(database) as store:
        store.prepare_search()
    loads, cli = [], []
    digests = set()
    for _ in range(repeats):
        args = [sys.executable, __file__, str(database), target, "--worker"]
        loads.append(json.loads(subprocess.check_output(args)))
        start = time.perf_counter_ns()
        response = subprocess.check_output([
            sys.executable, "-m", "graphician", "--db", str(database), "tool", "minimal_context",
            "--params", json.dumps({"target": target}),
        ])
        cli.append((time.perf_counter_ns() - start) / 1e6)
        context = json.loads(response)
        if not context.get("nodes"):
            raise ValueError(context.get("error", "missing results"))
        context.pop("_index", None)
        digests.add(hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest())
    if len(digests) != 1:
        raise ValueError("unstable CLI responses")
    data = dict(target=target, loads=loads, cli_ms=cli, context_digest=digests.pop(),
                median_load_ms=statistics.median(row["ms"] for row in loads),
                median_peak_mib=statistics.median(row["peak_kib"] for row in loads) / 1024,
                median_cli_ms=statistics.median(cli))
    if verify:
        data["graph_digest"] = json.loads(subprocess.check_output([*args, "--verify"]))["digest"]
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("target")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if not args.database.is_file() or args.repeats < 1:
        parser.error("provide an existing database and positive repeat count")
    print(json.dumps(load(args.database, args.verify) if args.worker else
                     benchmark(args.database, args.target, args.repeats, args.verify)))
