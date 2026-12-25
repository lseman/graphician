"""Build and update the stored graph from saved fragments.

An update first tries to patch only what the edit can change. Otherwise it
rebuilds the graph from fragments, which gives the same result more slowly.
"""

from __future__ import annotations

import hashlib
import logging
import os
from collections.abc import Iterable, Mapping
from pathlib import Path

from ...core.gc_pause import gc_paused
from ...core.graph import Graph
from ...extraction.compiler import apply_compiler_evidence, load_compiler_evidence
from ...extraction.fingerprint import extraction_fingerprint, parser_fingerprint
from ...extraction.fragments import FragmentCache, decode_fragment, encode_fragment
from ...extraction.incremental import (
    GraphDelta,
    RebuildRequiredError,
    declaration_dependents,
    file_extent_delta,
    graph_delta,
    interface_signature,
    strip_to_interface,
)
from ...extraction.languages.tsconfig_resolver import TSCONFIG_NAMES
from ...extraction.pipeline import DOCUMENT_SUFFIXES, MANIFEST_NAMES, ExtractionPipeline
from ...persistence.delta import DeltaMismatchError, apply_delta
from ...persistence.store import GraphStore

logger = logging.getLogger(__name__)

# Beyond this many edited files, rebuilding from fragments is the better use of time.
_MAX_FILES_IN_PLACE = 25


def scan_sources(
    pipeline: ExtractionPipeline,
    root: Path,
    indexed_hashes: Mapping[str, str],
) -> dict[str, str]:
    """Hash discovered files and retain changed bytes for this extraction pass."""
    pipeline._source_inputs.clear()
    pipeline._known_hashes = {}
    current: dict[str, str] = {}
    for path in pipeline.discover_files(root):
        try:
            content = path.read_bytes()
        except OSError:
            continue
        relative = path.relative_to(root).as_posix()
        current[relative] = hashlib.sha256(content).hexdigest()
        if indexed_hashes.get(relative) != current[relative]:
            pipeline._source_inputs[path] = content
    pipeline._known_hashes = current
    return current


def full_graph(
    store: GraphStore,
    pipeline: ExtractionPipeline,
    root: Path,
    *,
    reuse: bool = False,
    parsed: dict[str, tuple[str, bytes]] | None = None,
) -> Graph:
    """Build ``root``, saving fragments and optionally replaying unchanged ones.

    ``parsed`` holds new fragments the caller already extracted.
    """
    key = _fragment_key(root)
    stored = store.load_fragments(key) if reuse else {}
    cache = FragmentCache({**stored, **(parsed or {})}, dict(parsed or {}))
    graph = pipeline.build(root, fragments=cache)
    store.save_fragments(key, cache.added, set(pipeline._file_hashes))
    _apply_evidence(graph, root)
    return graph


def refresh_graph(
    store: GraphStore,
    pipeline: ExtractionPipeline,
    root: Path,
    *,
    parsed: dict[str, tuple[str, bytes]] | None = None,
) -> Graph:
    """Return the current graph of ``root``, ready to replace the stored one.

    Only changed files are parsed, and everything else is resolved afresh, so
    the result matches a clean build. History and enrichment results are carried
    over from the stored graph.
    """
    previous = store.get_file_hashes()
    graph = full_graph(store, pipeline, root, reuse=True, parsed=parsed)
    unchanged = {
        path for path, digest in pipeline._file_hashes.items() if previous.get(path) == digest
    }
    store.carry_forward(graph, unchanged)
    return graph


def mark_current(store: GraphStore, root: Path, paths: Iterable[str]) -> None:
    """Allow later updates to patch the graph just saved for ``paths``."""
    store.prepare_search()
    store.set_metadata("parser_fingerprint", parser_fingerprint())
    inputs = _inputs_digest(root, paths)
    if inputs is not None:
        store.set_update_marker(inputs)


@gc_paused()
def update_in_place(
    store: GraphStore,
    pipeline: ExtractionPipeline,
    root: Path,
    hashes: dict[str, str] | None = None,
    *,
    revision: str | None = None,
    parsed: dict[str, tuple[str, bytes]] | None = None,
) -> bool:
    """Patch body edits and bounded declaration-dependent closures.

    ``hashes`` maps every source file to its content hash, in discovery order.
    Returns False, without touching the graph, when the edit or the stored graph
    calls for a rebuild. ``GRAPHICIAN_INCREMENTAL=0`` always does. Fragments
    extracted along the way are added to ``parsed`` for the rebuild to reuse.
    """
    if os.environ.get("GRAPHICIAN_INCREMENTAL") == "0":
        return False
    indexed = store.get_file_hashes()
    if hashes is None:
        hashes = _source_hashes(pipeline, root, indexed)
    pipeline._known_hashes = hashes
    inputs = _inputs_digest(root, hashes)
    if inputs is None or not store.matches_update_marker(inputs):
        return False
    if indexed.keys() != hashes.keys():
        return False
    changed = {path for path, digest in hashes.items() if indexed[path] != digest}
    if not 0 < len(changed) <= _MAX_FILES_IN_PLACE:
        return False
    key = _fragment_key(root)
    saved = store.fragment_hashes(key)
    # Fragments newer than the graph mean that a save did not complete.
    stale = any(indexed.get(path) != digest for path, digest in saved.items())
    if stale or not changed <= saved.keys():
        return False
    if any(
        Path(path).suffix.lower() in DOCUMENT_SUFFIXES or Path(path).name.lower() in MANIFEST_NAMES
        for path in changed
    ) or store.has_enrichments_from(sorted(changed)):
        return False

    surface_changed = definitions_changed = False
    versions: dict[str, tuple[bytes, bytes]] = {}
    added: dict[str, tuple[str, bytes]] = {}
    for path in sorted(changed):
        fragment, file_hashes = pipeline.extract_file(root / path, root)
        if not fragment.node_count():
            return False
        old, new = store.load_fragment(path), encode_fragment(fragment)
        added[path] = file_hashes[path], new
        if parsed is not None:
            parsed[path] = added[path]
        pair = decode_fragment(old), decode_fragment(new)
        if interface_signature(pair[0]) != interface_signature(pair[1]):
            surface_changed = True
            definitions_changed |= (interface_signature(pair[0], results=False)
                                    != interface_signature(pair[1], results=False))
        if any(node.properties.get("pending_mentions") for graph in pair for _, node in graph.nodes()):
            logger.info("Rebuilding: what other files see of %s changed", path)
            return False
        versions[path] = old, new

    # When every resolver input is byte-for-byte identical, only file extent
    # metadata and the saved source hashes/fragments need publication.
    extents = GraphDelta()
    extent_interfaces: dict[str, tuple[str, bytes]] = {}
    for path, (old, new) in versions.items():
        old_graph = decode_fragment(old, search_names=False)
        new_graph = decode_fragment(new, search_names=False)
        metadata = file_extent_delta(old_graph, new_graph)
        if metadata is None:
            break
        extents.file_extents.update(metadata.file_extents)
        extent_interfaces[path] = added[path][0], encode_fragment(strip_to_interface(new_graph))
    else:
        try:
            apply_delta(store, extents, fragment_key=key, fragments=added,
                        interfaces=extent_interfaces, revision=revision)
        except DeltaMismatchError:
            return False
        store.prepare_search()
        store.set_update_marker(inputs)
        return True

    cached = store.load_interfaces(key)
    interfaces: dict[str, tuple[str, bytes]] = {}
    affected = set(changed)
    shared_graphs: dict[str, Graph] = {}
    if surface_changed:
        # Mentions and type/configuration changes retain the conservative route.
        if definitions_changed and any(Path(path).suffix.lower() in DOCUMENT_SUFFIXES for path in hashes):
            return False
        for path in hashes:
            if path in versions:
                continue
            entry = cached.get(path)
            if entry is not None and entry[0] == saved.get(path):
                shared_graphs[path] = decode_fragment(entry[1], search_names=False)
            else:
                shared_graphs[path] = strip_to_interface(decode_fragment(store.load_fragment(path), search_names=False))
                interfaces[path] = saved[path], encode_fragment(shared_graphs[path])
        try:
            affected = declaration_dependents(
                {path: (decode_fragment(pair[0], search_names=False), decode_fragment(pair[1], search_names=False))
                 for path, pair in versions.items()}, shared_graphs,
            )
        except RebuildRequiredError:
            return False
        if len(affected) > _MAX_FILES_IN_PLACE:
            return False
    before: list[Graph] = []
    after: list[Graph] = []
    names: set[str] = set()
    # Discovery order decides which file defines a node that several share.
    for path in hashes:
        if path in versions:
            old_graph, new_graph = (decode_fragment(v, search_names=False) for v in versions[path])
            names.update(node.qualified_name for graph in (old_graph, new_graph)
                         for _, node in graph.nodes())
            before.append(old_graph)
            after.append(new_graph)
            interfaces[path] = added[path][0], encode_fragment(
                strip_to_interface(decode_fragment(versions[path][1]))
            )
        elif path in saved:
            if path in affected:
                shared = decode_fragment(store.load_fragment(path), search_names=False)
                names.update(node.qualified_name for _, node in shared.nodes())
                before.append(shared)
                after.append(shared)
                continue
            entry = cached.get(path)
            if path in shared_graphs:
                shared = shared_graphs[path]
            elif entry is not None and entry[0] == saved[path]:
                shared = decode_fragment(entry[1], search_names=False)
            else:
                shared = strip_to_interface(decode_fragment(store.load_fragment(path)))
                interfaces[path] = saved[path], encode_fragment(shared)
            before.append(shared)
            after.append(shared)

    try:
        delta = graph_delta(before, after, names, pipeline)
        apply_delta(
            store, delta, fragment_key=key, fragments=added, interfaces=interfaces,
            revision=revision,
        )
    except RebuildRequiredError as exc:
        logger.info("Rebuilding: %s", exc)
        return False
    except DeltaMismatchError as exc:
        logger.warning("Rebuilding: the stored graph does not match its fragments (%s)", exc)
        return False
    store.prepare_search()
    store.set_update_marker(inputs)
    return True


def _fragment_key(root: Path) -> str:
    # Fragments depend on the extraction code and may embed the repository path.
    return f"{parser_fingerprint()}:{root}"


def _source_hashes(pipeline: ExtractionPipeline, root: Path, indexed: dict[str, str] | None = None) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for path in pipeline.discover_files(root):
        try:
            raw = path.read_bytes()
            relative = path.relative_to(root).as_posix()
            hashes[relative] = hashlib.sha256(raw).hexdigest()
            if indexed is not None and indexed.get(relative) != hashes[relative]:
                pipeline._source_inputs[path] = raw
        except OSError:
            continue
    return hashes


def _inputs_digest(root: Path, paths: Iterable[str]) -> str | None:
    """Digest what resolution reads besides source files.

    None means updates must rebuild: compiler evidence applies to the whole graph.
    """
    if _evidence_path(root).exists():
        return None
    digest = hashlib.sha256(f"{extraction_fingerprint()}:{root}".encode())
    directories = {parent for path in paths for parent in Path(path).parents} | {Path()}
    for directory in sorted(directories):
        for name in TSCONFIG_NAMES:
            config = root / directory / name
            if config.is_file():
                content = hashlib.sha256(config.read_bytes()).hexdigest()
                digest.update(f"\0{(directory / name).as_posix()}\0{content}".encode())
    return digest.hexdigest()


def _evidence_path(root: Path) -> Path:
    return root / ".graphician" / "compiler-evidence.json"


def _apply_evidence(graph: Graph, root: Path) -> None:
    path = _evidence_path(root)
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
