"""One scoped byte snapshot shared by hashing and language extraction.

The context is local to the executing thread/task and never caches file stats.
A later refresh reads the filesystem again, including rapid same-size edits.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

_current: ContextVar[tuple[Path, bytes] | None] = ContextVar('graphician_source', default=None)


def source_bytes(path: Path) -> bytes:
    current = _current.get()
    return current[1] if current is not None and current[0] == path else path.read_bytes()


@contextmanager
def source_snapshot(path: Path, raw: bytes):
    token = _current.set((path, raw))
    try:
        yield
    finally:
        _current.reset(token)
