"""Reuse one immutable matrix across short-lived, committed query sessions."""

from __future__ import annotations

import sqlite3
from threading import Lock
from typing import Any

Matrix = tuple[list[str], Any, Any]
Key = tuple[str, str, str | None, str]
_MAX_BYTES = 64 * 1024 * 1024
_lock = Lock()
_latest: tuple[Key, Matrix] | None = None


def snapshot_key(conn: sqlite3.Connection, model: str) -> Key | None:
    # A transaction may contain unpublished changes. Structural edits clear
    # the projection version; rebuilding it publishes a fresh random generation.
    if conn.in_transaction:
        return None
    metadata = dict(conn.execute(
        "SELECT key,value FROM meta WHERE key IN "
        "('search_projection_version','search_projection_generation','embedding_generation')"
    ))
    generation = metadata.get("search_projection_generation")
    if not generation or not metadata.get("search_projection_version"):
        return None
    filename = conn.execute("PRAGMA database_list").fetchone()[2]
    if not filename:
        return None
    return filename, generation, metadata.get("embedding_generation"), model


def lookup(key: Key) -> Matrix | None:
    with _lock:
        return _latest[1] if _latest is not None and _latest[0] == key else None


def publish(key: Key, entry: Matrix) -> None:
    global _latest
    names, matrix, norms = entry
    if not names or matrix.nbytes + norms.nbytes > _MAX_BYTES:
        return
    matrix.flags.writeable = norms.flags.writeable = False
    with _lock:
        _latest = key, entry
