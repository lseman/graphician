"""Measure committed body edits plus BM25 retrieval on a disposable database copy.

Run python -m benchmarks.content_refresh from the Graphician repository root.
Excludes extraction and embedding refresh. Check every timed result against
independent full graph retrieval outside the timed interval.
"""

import json
import sqlite3
import statistics
import tempfile
import time
from contextlib import closing
from pathlib import Path

from graphician.analysis.search.content import content_search
from graphician.persistence.store import GraphStore


def main():
    query = "token budget"
    samples = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "snapshot.db"
        with (
            closing(sqlite3.connect("file:graphician.db?mode=ro", uri=True)) as source,
            closing(sqlite3.connect(path)) as destination,
        ):
            source.backup(destination)
        with GraphStore(path) as store:
            with closing(store.load_query_graph(query, with_edges=True)) as view:
                if not content_search(view, query):
                    raise RuntimeError("Expected an indexed Graphician repository")
            for i in range(8):
                start = time.perf_counter()
                edited = store.conn.execute(
                    "UPDATE nodes SET source_text=source_text || ? WHERE name='_minimal_context'",
                    (f"\n# token budget {i}",),
                )
                if edited.rowcount != 1:
                    raise RuntimeError("Expected exactly one _minimal_context definition")
                store.conn.commit()
                with closing(store.load_query_graph(query, with_edges=True)) as view:
                    actual = content_search(view, query)
                samples.append(1000 * (time.perf_counter() - start))
                if actual != content_search(store.load_graph(), query):
                    raise RuntimeError(f"Retrieval differed after edit {i}")
    print(json.dumps({"median_ms": statistics.median(samples), "samples_ms": samples}))


if __name__ == "__main__":
    main()
