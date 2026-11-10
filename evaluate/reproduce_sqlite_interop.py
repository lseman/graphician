"""Check mixed native/Python SQLite handles using an isolated temporary DB."""

import argparse
import contextlib
import json
import sqlite3
import tempfile
from pathlib import Path

from graphician._extract import HAS_RUST, sqlite_runtime_identity
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response_cached
from graphician.persistence import store as persistence
from graphician.persistence.sqlite_runtime import native_sqlite_compatible
from graphician.persistence.store import GraphStore


def reproduce():
    report = {"python_sqlite_version": sqlite3.sqlite_version, "native_available": HAS_RUST,
              "native_sqlite_version": sqlite_runtime_identity()[0] if sqlite_runtime_identity else None,
              "native_sqlite_compatible": native_sqlite_compatible()}
    if not HAS_RUST:
        raise RuntimeError("Native extension required for this reproduction")
    original_save, original_load = persistence.save_graph_sqlite, persistence.load_graph_sqlite
    persistence.save_graph_sqlite = None
    dispatches = 0

    def tracked_load(*args):
        nonlocal dispatches
        dispatches += 1
        return original_load(*args)

    if original_load is not None:
        persistence.load_graph_sqlite = tracked_load
    try:
        with tempfile.TemporaryDirectory(prefix="graphician-sqlite-interop-") as directory:
            reader = writer = None
            try:
                database = Path(directory) / "graph.db"
                graph = Graph()
                graph.add_node(Node.new(NodeKind.FUNCTION, "original"))
                with GraphStore(database) as store:
                    store.save_graph(graph)
                reader = sqlite3.connect(database)
                writer = GraphStore(database)
                reader.execute("BEGIN")
                reader.execute("SELECT count(*) FROM nodes").fetchone()
                report["initial_query_nodes"] = tool_response_cached(str(database), "status", {"no_hints": True})["nodes"]
                graph.add_node(Node.new(NodeKind.FUNCTION, "added"))
                writer.save_graph(graph)
                report["updated_query_nodes"] = tool_response_cached(str(database), "status", {"no_hints": True})["nodes"]
                report["integrity"] = writer._conn.execute("PRAGMA integrity_check").fetchone()[0]
                report["passed"] = report["updated_query_nodes"] == 2 and report["integrity"] == "ok"
            finally:
                for handle in (reader, writer):
                    if handle is not None:
                        with contextlib.suppress(sqlite3.Error):
                            handle.close()
    except sqlite3.Error as error:
        report.update(passed=False, error_type=type(error).__name__, error=str(error))
    finally:
        persistence.save_graph_sqlite, persistence.load_graph_sqlite = original_save, original_load
        report["native_load_dispatches"] = dispatches
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = reproduce()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
