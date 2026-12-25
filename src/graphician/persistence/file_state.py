"""Store source hashes, saved extraction results and the in-place update marker."""

from __future__ import annotations

import json
from typing import Any

from .connection import UPDATE_MARKER, StoreConnection
from .records import ENRICHMENTS
from .utils import now_unix


class FileStateStore(StoreConnection):
    """What was indexed, and whether the stored graph can be patched."""

    def get_file_hashes(self) -> dict[str, str]:
        """Get all stored file hashes."""
        rows = self._conn.execute("SELECT path, hash FROM file_state").fetchall()
        return {row["path"]: row["hash"] for row in rows}

    def get_file_state(self) -> dict[str, dict[str, Any]]:
        """Get all file state entries with timestamps."""
        rows = self._conn.execute("SELECT path, hash, indexed_at_unix FROM file_state").fetchall()
        return {
            row["path"]: {
                "hash": row["hash"],
                "indexed_at": row["indexed_at_unix"],
            }
            for row in rows
        }

    def set_file_hash(self, path: str, hash_val: str) -> None:
        """Store a file hash for incremental update detection."""
        now_unix_ts = int(now_unix())
        self._conn.execute(
            "INSERT OR REPLACE INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
            (path, hash_val, now_unix_ts),
        )

    def set_file_hashes(self, hashes: dict[str, str]) -> None:
        """Bulk store file hashes."""
        now_unix_ts = int(now_unix())
        self._conn.execute("DELETE FROM file_state")
        self._conn.executemany(
            "INSERT OR REPLACE INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
            [(p, h, now_unix_ts) for p, h in hashes.items()],
        )

    def get_changed_files(self, current_hashes: dict[str, str]) -> tuple[list[str], list[str]]:
        """Compare current file hashes with stored hashes.

        Returns (changed_files, deleted_files).
        """
        stored = self.get_file_hashes()
        changed = [p for p, h in current_hashes.items() if stored.get(p) != h]
        deleted = [p for p in stored if p not in current_hashes]
        return changed, deleted

    def load_fragments(self, key: str) -> dict[str, tuple[str, bytes]]:
        """Return saved fragments produced under ``key``, by file path."""
        rows = self._conn.execute(
            "SELECT path, hash, payload FROM file_fragments WHERE key = ?", (key,)
        ).fetchall()
        return {row["path"]: (row["hash"], row["payload"]) for row in rows}

    def save_fragments(
        self, key: str, added: dict[str, tuple[str, bytes]], current_paths: set[str],
    ) -> None:
        """Add new fragments and drop those of other keys or vanished files."""
        with self._conn:
            self._conn.execute("DELETE FROM file_fragments WHERE key != ?", (key,))
            stored = {row[0] for row in self._conn.execute("SELECT path FROM file_fragments")}
            self._conn.executemany(
                "DELETE FROM file_fragments WHERE path = ?",
                [(path,) for path in stored - current_paths],
            )
            self._conn.execute("DELETE FROM file_interfaces WHERE key != ?", (key,))
            self._conn.executemany(
                "DELETE FROM file_interfaces WHERE path = ?",
                [(path,) for path in stored - current_paths],
            )
            self._conn.executemany(
                "INSERT OR REPLACE INTO file_fragments(path, key, hash, payload) VALUES (?, ?, ?, ?)",
                [(path, key, digest, payload) for path, (digest, payload) in added.items()],
            )

    def fragment_hashes(self, key: str) -> dict[str, str]:
        """Content hashes of the fragments saved under ``key``, by file path."""
        rows = self._conn.execute("SELECT path, hash FROM file_fragments WHERE key = ?", (key,))
        return {row["path"]: row["hash"] for row in rows}

    def load_fragment(self, path: str) -> bytes:
        row = self._conn.execute(
            "SELECT payload FROM file_fragments WHERE path = ?", (path,)
        ).fetchone()
        return row["payload"]

    def load_interfaces(self, key: str) -> dict[str, tuple[str, bytes]]:
        """Return saved interface fragments produced under ``key``, by file path."""
        rows = self._conn.execute(
            "SELECT path, hash, payload FROM file_interfaces WHERE key = ?", (key,)
        ).fetchall()
        return {row["path"]: (row["hash"], row["payload"]) for row in rows}

    def _row_extent(self) -> list[int]:
        return [
            value or 0
            for table in ("nodes", "edges", "file_fragments")
            for value in self._conn.execute(f"SELECT COUNT(*), MAX(rowid) FROM {table}").fetchone()
        ]

    def set_update_marker(self, inputs: str) -> None:
        """Record that the stored graph is what extraction made from ``inputs``."""
        self.set_metadata(UPDATE_MARKER, json.dumps([inputs, self._row_extent()]))

    def matches_update_marker(self, inputs: str) -> bool:
        """Whether nothing has rewritten the graph since it was marked."""
        stored = self.get_metadata(UPDATE_MARKER)
        return stored is not None and json.loads(stored) == [inputs, self._row_extent()]

    def has_enrichments_from(self, paths: list[str]) -> bool:
        """Whether enrichment edges start in any of ``paths``."""
        marked = " OR ".join("e.properties LIKE ?" for _ in ENRICHMENTS)
        files = ",".join("?" for _ in paths)
        return self._conn.execute(
            f"""SELECT 1 FROM nodes s JOIN edges e ON e.src_id = s.id
                WHERE s.source_uri IN ({files}) AND ({marked}) LIMIT 1""",
            [*paths, *(f'%"{name}"%' for name in ENRICHMENTS)],
        ).fetchone() is not None
