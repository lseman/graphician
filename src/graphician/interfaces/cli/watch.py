"""File watcher for incremental graph updates.

Watches a project directory and triggers incremental updates when source
files change. Uses OS-level file events via ``watchfiles`` with a short
debounce to combine bursts of edits.

Integrates with git hooks and the rebuild lock:
- Post-commit / post-merge / post-checkout hooks queue changed files
- The lock holder drains the pending queue and applies all changes in one pass
- The graph stores the git HEAD commit hash for provenance
"""

from __future__ import annotations

import contextlib
import logging
import sys
from pathlib import Path

from ...extraction.fingerprint import extraction_fingerprint, parser_fingerprint
from ...extraction.languages import LanguageRegistry
from ...extraction.pipeline import ExtractionPipeline
from ...persistence.store import GraphStore
from .rebuild import (
    apply_resource_limits,
    classify_pending_changes,
    drain_pending_changes,
    get_git_head,
    queue_pending_changes,
    rebuild_lock,
    write_build_config,
)
from .refresh import full_graph, mark_current, refresh_graph, scan_sources, update_in_place

logger = logging.getLogger(__name__)

# Debounce window in seconds — editor save bursts and branch switches
# collapse into a single rebuild.
WATCH_DEBOUNCE: float = 0.5


# Source file extensions to watch.
WATCHED_EXTENSIONS: frozenset[str] = frozenset({
    ".py", ".rs", ".ts", ".tsx", ".js", ".jsx", ".java", ".c", ".cpp",
    ".h", ".hpp", ".hh", ".hxx", ".go", ".rb", ".kt", ".swift", ".scala",
    ".cs", ".php", ".md", ".html", ".svg", ".toml", ".json",
})

# Directories to ignore.
IGNORED_DIRS: frozenset[str] = frozenset({
    ".git", "__pycache__", "node_modules", "target", "build", ".venv",
    "venv", ".tox", ".mypy_cache", ".pytest_cache", ".idea", ".vscode",
    "dist", "out", ".next", "coverage",
})

# Git-tracked extensions — only consider these when using git diff.
GIT_DIFF_EXTENSIONS: frozenset[str] = frozenset({
    ".py", ".rs", ".ts", ".tsx", ".js", ".jsx", ".java", ".c", ".cpp",
    ".h", ".hpp", ".hh", ".hxx", ".go", ".rb", ".kt", ".swift", ".scala",
    ".cs", ".php", ".md", ".html", ".svg", ".toml", ".json",
    ".yaml", ".yml", ".xml", ".cfg", ".ini", ".conf",
})


# ── Public entry point ────────────────────────────────────────────────


def cmd_watch(db_path: str, path: str) -> None:
    """Watch a path and incrementally update the graph when files change.

    Args:
        db_path: Path to the Graphician SQLite database.
        path: Project root directory to watch.
    """
    root = Path(path).resolve()
    if not root.exists():
        print(f"Error: {root} does not exist", file=sys.stderr)
        sys.exit(1)

    store = GraphStore(db_path)
    registry = LanguageRegistry()
    pipeline = ExtractionPipeline(registry, processes=True)

    # Persist build config (extensions / ignored dirs) so hooks can
    # re-read the same set of watched patterns.
    out_dir = root / ".graphician"
    out_dir.mkdir(exist_ok=True)
    write_build_config(
        out_dir,
        extensions={e.lstrip(".") for e in WATCHED_EXTENSIONS},
        ignored_dirs=IGNORED_DIRS,
    )

    print(f"watching {root} for graph updates (debounce {WATCH_DEBOUNCE}s)")

    # Initial update to catch up on anything changed while not watching.
    try:
        _run_update(store, pipeline, root, out_dir)
    except Exception as e:  # noqa: BLE001 -- initial update must not kill the watcher
        logger.warning("initial update failed for %s: %s", root, e)

    _watch_event_driven(store, pipeline, root, out_dir)


# ── Core update logic ────────────────────────────────────────────────


def _run_update(
    store: GraphStore,
    pipeline: ExtractionPipeline,
    root: Path,
    out_dir: Path,
) -> bool:
    """Run an incremental update.

    Returns True if a rebuild actually ran, False if nothing changed.
    """
    with rebuild_lock(out_dir) as acquired:
        if not acquired:
            _queue_file_changes(root, out_dir)
            return False
        pending = drain_pending_changes(out_dir)
        try:
            return _update_locked(store, pipeline, root, pending)
        except Exception:
            queue_pending_changes(out_dir, pending)
            raise


def _update_locked(store: GraphStore, pipeline: ExtractionPipeline,
                   root: Path, pending: list[Path]) -> bool:
    """Keep extraction and persistence under the same rebuild lock."""
    pipeline._source_inputs.clear()
    pipeline._known_hashes.clear()
    fingerprint = extraction_fingerprint()
    if store.get_metadata("extraction_fingerprint") != fingerprint:
        apply_resource_limits()
        graph = full_graph(store, pipeline, root,
                           reuse=store.get_metadata("parser_fingerprint") == parser_fingerprint())
        store.save_graph(graph, pipeline._file_hashes)
        mark_current(store, root, pipeline._file_hashes)
        store.set_metadata("extraction_fingerprint", fingerprint)
        store.set_metadata("repository_root", str(root))
        _stamp_git_head(store, root)
        logger.info("rebuilt graph after extraction code/backend change")
        return True

    stored_hashes = store.get_file_hashes()
    current_hashes = scan_sources(pipeline, root, stored_hashes)
    changed, deleted = store.get_changed_files(current_hashes)

    pending_changed, pending_deleted = classify_pending_changes(root, pending, current_hashes, stored_hashes)
    all_changed = list(dict.fromkeys([*changed, *pending_changed]))
    deleted = list(dict.fromkeys([*deleted, *pending_deleted]))

    if not all_changed and not deleted:
        return False

    # 4. Run the update.
    apply_resource_limits()
    parsed: dict[str, tuple[str, bytes]] = {}
    if not update_in_place(store, pipeline, root, current_hashes, parsed=parsed):
        graph = refresh_graph(store, pipeline, root, parsed=parsed)
        store.save_graph(graph, pipeline._file_hashes)
        mark_current(store, root, pipeline._file_hashes)

    # Stamp new HEAD.
    _stamp_git_head(store, root)

    logger.info(
        "updated: %s nodes, %s edges (changed=%d, deleted=%d)",
        store.get_metadata("node_count"),
        store.get_metadata("edge_count"),
        len(all_changed),
        len(deleted),
    )
    return True


def _queue_file_changes(root: Path, out_dir: Path) -> None:
    """Queue all source files for the rebuild lock holder to process."""
    with contextlib.suppress(Exception):
        pipeline = ExtractionPipeline(LanguageRegistry(), processes=True)
        files = pipeline.discover_files(root)
        queue_pending_changes(out_dir, files)


def _stamp_git_head(store: GraphStore, root: Path) -> None:
    """Store git HEAD commit hash in the graph metadata."""
    store.set_metadata("repository_root", str(root))
    head = get_git_head(root)
    if head:
        with contextlib.suppress(Exception):
            store.set_metadata("git_head", head)
            store.set_metadata("indexed_commit", head)


# ── OS-level file watching ───────────────────────────────────────────


def _watch_event_driven(store: GraphStore, pipeline: ExtractionPipeline, root: Path, out_dir: Path) -> None:
    """Process batched OS file events using the required watchfiles backend."""
    import watchfiles

    def relevant(_change, path):
        relative = Path(path).relative_to(root)
        return not any(part in IGNORED_DIRS for part in relative.parts) and _is_relevant_source(str(relative))

    for changes in watchfiles.watch(str(root), watch_filter=relevant, force_polling=False,
                                    debounce=max(1, int(WATCH_DEBOUNCE * 1000))):
        if changes:
            _run_update(store, pipeline, root, out_dir)


# ── Helpers ──────────────────────────────────────────────────────────


def _is_relevant_source(file_path: str) -> bool:
    """Return True if this file is a relevant source file to watch."""
    path = Path(file_path)

    # Check extension
    if path.suffix.lower() not in WATCHED_EXTENSIONS:
        return False

    # Check that no path component is in ignored dirs
    return all(part not in IGNORED_DIRS for part in path.parts)
