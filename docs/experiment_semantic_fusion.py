"""A/B the semantic channel inside hybrid_search on a real repository index.

Compares lexical-only search (``use_semantic=False``) against the fused
pipeline (lexical + FTS + dense embeddings via reciprocal-rank fusion) on
fixed, hand-labelled queries over ``graphician.db``.  Reports reciprocal
rank of the first relevant hit, top-5 set overlap (did fusion move anything
at all), and per-config latency.

Run from the repository root:

    .venv/bin/python docs/experiment_semantic_fusion.py [--db graphician.db]

Writes ``evaluate/results/semantic-fusion-ab.json`` next to the other
experiment results.  Deterministic: same database, same queries, same order.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from graphician.analysis.search import hybrid_search
from graphician.persistence.store import GraphStore

# (query, acceptable ground-truth qualified names).  Every qname below was
# verified to exist in the indexed repository; a query is "relevant" when any
# of its qnames appears in the result list.
QUERIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "how does hybrid search fuse lexical and semantic results",
        ("file::src/graphician/analysis/search/search.py::hybrid_search",),
    ),
    (
        "where are node embeddings stored in the database",
        (
            "file::src/graphician/persistence/store.py::GraphStore::save_embeddings",
            "file::src/graphician/persistence/store.py::GraphStore::rebuild_embeddings",
            "file::src/graphician/persistence/store.py::GraphStore::refresh_embeddings",
            "file::src/graphician/persistence/store.py::GraphStore::_migrate_embeddings_composite_key",
            "file::src/graphician/persistence/store.py::GraphStore::semantic_search",
        ),
    ),
    (
        "how are local hash embedding vectors computed",
        ("file::src/graphician/persistence/embeddings/local.py::semantic_embedding",),
    ),
    (
        "how does the embed CLI command build vectors",
        ("file::src/graphician/interfaces/cli/__init__.py::cmd_embed",),
    ),
    (
        "how is reciprocal rank fusion computed",
        ("file::src/graphician/analysis/search/fusion.py::reciprocal_rank_fusion",),
    ),
    (
        "how does incremental update apply changed files",
        (
            "file::src/graphician/persistence/store.py::GraphStore::save_graph_incremental",
            "file::src/graphician/persistence/store.py::GraphStore::_save_graph_incremental_native",
            "file::src/graphician/interfaces/cli/__init__.py::cmd_update",
            "file::src/graphician/interfaces/cli/refresh.py::update_in_place",
        ),
    ),
    (
        "how are learned embedding models loaded for query encoding",
        (
            "file::src/graphician/persistence/embeddings/learned.py::get_encoder",
            "file::src/graphician/persistence/embeddings/learned.py::encode_texts",
        ),
    ),
    (
        "how does the semantic search channel score stored vectors",
        (
            "file::src/graphician/analysis/search/semantic_channel.py::_semantic_hits",
            "file::src/graphician/persistence/store.py::GraphStore::semantic_search",
        ),
    ),
    # Vocabulary-mismatch queries: dense retrieval's home turf, where lexical
    # overlap between question and identifier is weak.
    (
        "detect which symbols changed since the last commit",
        (
            "file::src/graphician/analysis/changes/detection.py::detect_changes",
            "file::src/graphician/interfaces/cli/__init__.py::cmd_detect_changes",
            "file::src/graphician/interfaces/cli/response/temporal.py::detect_changes_json",
        ),
    ),
    (
        "build the knowledge graph from source files",
        ("file::src/graphician/interfaces/cli/__init__.py::cmd_build_full",),
    ),
    (
        "show which functions call this one",
        (
            "file::src/graphician/analysis/paths.py::callers_of",
            "file::src/graphician/interfaces/cli/__init__.py::cmd_callers",
        ),
    ),
    (
        "what happens to the index when a file is deleted",
        ("file::src/graphician/persistence/store.py::GraphStore::delete_sources",),
    ),
    (
        "where do we persist vectors to disk",
        (
            "file::src/graphician/persistence/store.py::GraphStore::save_embeddings",
            "file::src/graphician/persistence/embeddings/local.py::encode_embedding",
        ),
    ),
    (
        "how does the tool know what changed between runs",
        (
            "file::src/graphician/interfaces/cli/refresh.py::_source_hashes",
            "file::src/graphician/persistence/store.py::GraphStore::get_file_state",
        ),
    ),
    (
        "which parts of the graph are disconnected or missing links",
        ("file::src/graphician/analysis/communities/gaps.py::knowledge_gaps",),
    ),
    (
        "how are calls between functions matched to definitions",
        ("file::src/graphician/extraction/call_resolution.py::resolve_call_placeholders",),
    ),
)

LIMIT = 10


def _first_rank(results: list[dict[str, Any]], relevant: tuple[str, ...]) -> int | None:
    """1-based rank of the first relevant hit, or None when absent."""
    for rank, row in enumerate(results, 1):
        if row.get("qualified_name") in relevant:
            return rank
    return None


def _top5(results: list[dict[str, Any]]) -> set[str]:
    return {row["qualified_name"] for row in results[:5]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="graphician.db", type=Path)
    args = parser.parse_args()

    rows: list[dict[str, Any]] = []
    fused_samples: list[float] = []  # in call order; first pays model load + matrix build
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        models = dict(store.embedding_models())
        for query, relevant in QUERIES:
            row: dict[str, Any] = {"query": query, "relevant": list(relevant)}
            for label, use_semantic in (("lexical", False), ("fused", True)):
                start = time.perf_counter()
                out = hybrid_search(graph, query, limit=LIMIT, store=store,
                                    use_semantic=use_semantic)
                elapsed_ms = (time.perf_counter() - start) * 1000
                if use_semantic:
                    fused_samples.append(elapsed_ms)
                results = out["results"]
                rank = _first_rank(results, relevant)
                row[label] = {
                    "rank": rank,
                    "rr": round(1.0 / rank, 4) if rank else 0.0,
                    "top5": sorted(_top5(results)),
                    "ms": round(elapsed_ms, 1),
                    "hit_count": len(results),
                }
            row["top5_moved"] = row["lexical"]["top5"] != row["fused"]["top5"]
            rows.append(row)

    def mrr(key: str) -> float:
        vals = [r[key]["rr"] for r in rows]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    summary = {
        "db": str(args.db),
        "embedding_models": models,
        "limit": LIMIT,
        "queries": len(rows),
        "mrr@10_lexical": mrr("lexical"),
        "mrr@10_fused": mrr("fused"),
        "top5_moved_count": sum(1 for r in rows if r["top5_moved"]),
        "avg_ms_lexical": round(sum(r["lexical"]["ms"] for r in rows) / len(rows), 1),
        "avg_ms_fused": round(sum(r["fused"]["ms"] for r in rows) / len(rows), 1),
        # The first fused call pays one-time costs (learned-model load,
        # decoded-matrix build); warm calls are what a long-lived MCP/watch
        # process actually serves.
        "init_ms_first_fused": round(fused_samples[0], 1) if fused_samples else None,
        "avg_ms_fused_warm": (
            round(sum(fused_samples[1:]) / len(fused_samples[1:]), 1)
            if len(fused_samples) > 1
            else None
        ),
    }

    print(json.dumps(summary, indent=2))
    for row in rows:
        mark = "moved" if row["top5_moved"] else "same "
        print(
            f"[{mark}] lex_rank={row['lexical']['rank']} fused_rank={row['fused']['rank']}"
            f"  {row['query'][:60]}"
        )

    out_path = Path("evaluate/results/semantic-fusion-ab.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
