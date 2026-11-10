"""Allow native database handles only when Python shares their SQLite runtime."""

from __future__ import annotations

import _sqlite3
import sqlite3
from functools import lru_cache

from .._extract import sqlite_runtime_identity


def _python_sqlite_identity() -> tuple[str, int] | None:
    filename = getattr(_sqlite3, "__file__", None)
    if not isinstance(filename, str):
        # A built-in module may hide its statically linked SQLite. Looking up
        # a global symbol could identify an unrelated library in the process.
        return None
    try:
        import ctypes
        library = ctypes.CDLL(filename)
        address = ctypes.cast(library.sqlite3_libversion, ctypes.c_void_p).value
    except (ImportError, AttributeError, OSError, TypeError, ValueError):
        return None
    return (sqlite3.sqlite_version, address) if address is not None else None


@lru_cache(maxsize=1)
def native_sqlite_compatible() -> bool:
    """Separate SQLite copies do not share same-process lock bookkeeping."""
    if sqlite_runtime_identity is None:
        return False
    python_identity = _python_sqlite_identity()
    if python_identity is None:
        return False
    try:
        return sqlite_runtime_identity() == python_identity
    except (RuntimeError, TypeError, ValueError):
        return False
