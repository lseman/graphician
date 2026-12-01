"""Extract files in worker processes.

Extraction is mostly Python code, so threads take turns on the interpreter lock.
Processes parse on separate cores and send each file's graph fragment back to be
merged in discovery order, which keeps the result identical to a serial build.
"""

from __future__ import annotations

import gc
import multiprocessing
import os
from collections.abc import Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..core.graph import Graph
from .languages import Language, LanguageRegistry

# Below this many files, starting workers costs more than it saves.
MIN_FILES = 64
MAX_WORKERS = 8

Fragment = tuple[Graph, dict[str, str]]

_worker_state: tuple[LanguageRegistry, Path, bool] | None = None


def worker_count() -> int:
    """Number of extraction processes; ``GRAPHICIAN_WORKERS`` overrides it."""
    configured = os.environ.get("GRAPHICIAN_WORKERS", "")
    if configured.isdigit():
        return max(1, int(configured))
    if hasattr(os, "sched_getaffinity"):
        available = len(os.sched_getaffinity(0))
    else:
        available = os.cpu_count() or 1
    return min(MAX_WORKERS, available)


def _start_worker(languages: frozenset[Language], root: Path, strict: bool) -> None:
    global _worker_state
    # Workers live only for one build and create no cyclic garbage worth collecting.
    gc.disable()
    _worker_state = (LanguageRegistry(languages), root, strict)


def _extract(path: Path) -> Fragment:
    from .pipeline import ExtractionPipeline

    assert _worker_state is not None
    registry, root, strict = _worker_state
    pipeline = ExtractionPipeline(registry, strict=strict, workers=1)
    pipeline._process_file(path, root)
    return pipeline.graph, pipeline._file_hashes


def extract_in_processes(
    files: Sequence[Path],
    root: Path,
    languages: frozenset[Language],
    *,
    strict: bool,
    workers: int,
) -> Iterator[Fragment]:
    """Yield one fragment per file, in the order of ``files``."""
    # "fork" is unsafe once threads exist, as they do in long-running servers.
    methods = multiprocessing.get_all_start_methods()
    context = multiprocessing.get_context("forkserver" if "forkserver" in methods else "spawn")
    if context.get_start_method() == "forkserver":
        context.set_forkserver_preload([__name__.rpartition(".")[0] + ".pipeline"])
    chunk = max(1, min(32, len(files) // (workers * 8)))
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=context,
        initializer=_start_worker,
        initargs=(languages, root, strict),
    ) as executor:
        yield from executor.map(_extract, files, chunksize=chunk)
