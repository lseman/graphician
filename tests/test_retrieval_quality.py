"""Guard lexical retrieval accuracy on this repository's labeled smoke queries.

Learned embeddings need downloaded weights, so this covers only the channels
every installation has. The corpus is this repository's own source, so ordinary
edits move individual ranks. The loose floors catch broken retrieval, not small
ranking changes; use ``graphician eval`` on pinned repositories for those.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from graphician.analysis.search import hybrid_search
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.persistence.store import GraphStore

ROOT = Path(__file__).parents[1]


def test_labeled_queries_find_their_files(tmp_path):
    config = tomllib.loads((ROOT / "evaluate/configs/graphician.toml").read_text())
    ranks = {}
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(ExtractionPipeline(LanguageRegistry()).build(ROOT / "src"))
        graph = store.load_graph()
        for case in config["search_queries"]:
            relevant = {path.removeprefix("src/") for path in case["relevant_files"]}
            results = hybrid_search(graph, case["query"], store=store)["results"]
            files = list(dict.fromkeys(hit["source_uri"] for hit in results))
            ranks[case["query"]] = next(
                (rank for rank, path in enumerate(files, 1) if path in relevant), None)
    mrr = sum(1 / rank for rank in ranks.values() if rank) / len(ranks)
    found = sum(rank is not None and rank <= 5 for rank in ranks.values())
    assert mrr >= 0.4, ranks
    assert found >= 4, ranks
