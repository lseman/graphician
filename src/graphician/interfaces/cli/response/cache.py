"""Bounded process-lifetime graph cache, validated against database and WAL stamps."""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from threading import Lock

from ....core.graph import Graph

_FileStamp = tuple[int, int, int, int, int]
_DatabaseStamp = tuple[_FileStamp, _FileStamp | None]
_CACHE_CAPACITY = 4
_cache_data: OrderedDict[str, tuple[_DatabaseStamp, Graph]] = OrderedDict()
_cache_lock = Lock()


def _cache_key(db_path: str) -> str:
    return str(Path(db_path).resolve())


def _database_stamp(db_path: str) -> _DatabaseStamp | None:
    def stamp(path: Path, *, wal: bool = False) -> _FileStamp | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        if wal and stat.st_size <= 32:
            return None  # An empty WAL can appear/disappear when readers open.
        return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)

    canonical = _cache_key(db_path)
    database = stamp(Path(canonical))
    if database is None:
        return None
    return database, stamp(Path(canonical + "-wal"), wal=True)


def _load_cached(db_path: str) -> Graph | None:
    """Load graph from process-lifetime cache if DB unchanged."""
    key = _cache_key(db_path)
    with _cache_lock:
        entry = _cache_data.get(key)
    if entry is None:
        return None
    fingerprint, graph = entry
    current = _database_stamp(db_path) == fingerprint
    with _cache_lock:
        # Another query may have replaced this entry while stat() ran.
        if _cache_data.get(key) is entry:
            if current:
                _cache_data.move_to_end(key)
            else:
                del _cache_data[key]

    return graph if current else None


def _cache_put(db_path: str, graph: Graph, fingerprint: _DatabaseStamp | None) -> None:
    if fingerprint is None or _database_stamp(db_path) != fingerprint:
        return  # A write during loading must not stamp the older read as current.
    with _cache_lock:
        key = _cache_key(db_path)
        _cache_data[key] = (fingerprint, graph)
        _cache_data.move_to_end(key)
        while len(_cache_data) > _CACHE_CAPACITY:
            _cache_data.popitem(last=False)
