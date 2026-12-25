"""Query the full-text index of symbol names."""

from __future__ import annotations

from .connection import StoreConnection


class TextSearchStore(StoreConnection):
    """FTS5 index maintenance and lookup."""

    def rebuild_fts(self) -> int:
        """Rebuild the durable FTS index and return indexed row count."""
        with self._conn:
            self._conn.execute("DELETE FROM nodes_fts")
            self._conn.execute(
                "INSERT INTO nodes_fts (rowid, kind, name, qualified_name) "
                "SELECT id, kind, name, qualified_name FROM nodes"
            )
        return int(self._conn.execute("SELECT COUNT(*) FROM nodes_fts").fetchone()[0])

    def fts_stats(self) -> int:
        """Return the number of rows in the FTS5 index."""
        row = self._conn.execute("SELECT COUNT(*) as cnt FROM nodes_fts").fetchone()
        return row["cnt"] if row else 0

    def fts_search(self, query: str, limit: int = 20) -> list[tuple[str, float]]:
        """Full-text search via the FTS5 ``nodes_fts`` virtual table.

        Returns ``(qualified_name, bm25_score)`` pairs ordered by relevance
        (bm25 is negative; we negate so higher = better).
        Returns an empty list if the FTS table is not yet populated or the
        query contains no indexable tokens.

        Mirrors the Rust ``fts_search`` from ``persistence/database/mod.rs``.
        """
        if not query or not query.strip() or limit <= 0:
            return []

        from .fts import build_fts5_query

        safe_query = build_fts5_query(query)
        if not safe_query:
            return []

        try:
            sql = (
                "SELECT n.qualified_name, bm25(nodes_fts) "
                "FROM nodes_fts "
                "JOIN nodes n ON nodes_fts.rowid = n.id "
                "WHERE nodes_fts MATCH ? "
                "ORDER BY bm25(nodes_fts) "
                "LIMIT ?"
            )
            rows = self._conn.execute(sql, (safe_query, limit)).fetchall()
        except Exception:  # noqa: BLE001 -- FTS5 MATCH syntax errors vary by query content
            return []

        results: list[tuple[str, float]] = []
        for qname, score in rows:
            results.append((qname, score))
        return results
