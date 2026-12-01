"""Build the graph from saved fragments, for full builds and updates alike."""

from __future__ import annotations

import logging
from pathlib import Path

from ...core.graph import Graph
from ...extraction.compiler import apply_compiler_evidence, load_compiler_evidence
from ...extraction.fingerprint import extraction_fingerprint
from ...extraction.fragments import FragmentCache
from ...extraction.pipeline import ExtractionPipeline
from ...persistence.store import GraphStore

logger = logging.getLogger(__name__)


def full_graph(
    store: GraphStore, pipeline: ExtractionPipeline, root: Path, *, reuse: bool = False,
) -> Graph:
    """Build ``root``, saving fragments and optionally replaying unchanged ones."""
    # Fragments depend on the extraction code and may embed the repository path.
    key = f"{extraction_fingerprint()}:{root}"
    cache = FragmentCache(store.load_fragments(key) if reuse else {})
    graph = pipeline.build(root, fragments=cache)
    store.save_fragments(key, cache.added, set(pipeline._file_hashes))
    _apply_evidence(graph, root)
    return graph


def refresh_graph(store: GraphStore, pipeline: ExtractionPipeline, root: Path) -> Graph:
    """Return the current graph of ``root``, ready to replace the stored one.

    Only changed files are parsed, and everything else is resolved afresh, so
    the result matches a clean build. History and enrichment results are carried
    over from the stored graph.
    """
    previous = store.get_file_hashes()
    graph = full_graph(store, pipeline, root, reuse=True)
    unchanged = {
        path for path, digest in pipeline._file_hashes.items() if previous.get(path) == digest
    }
    store.carry_forward(graph, unchanged)
    return graph


def _apply_evidence(graph: Graph, root: Path) -> None:
    path = root / ".graphician" / "compiler-evidence.json"
    if not path.exists():
        return
    evidence = load_compiler_evidence(path)
    report = apply_compiler_evidence(graph, evidence)
    logger.info(
        "Compiler enrichment (%s): added=%d upgraded=%d unresolved=%d",
        evidence.provider,
        report.added,
        report.upgraded,
        report.unresolved,
    )
