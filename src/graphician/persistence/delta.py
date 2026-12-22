"""Patch a stored graph with the difference an edit made, without loading it."""

from __future__ import annotations

import json
import sqlite3
from typing import TYPE_CHECKING

from ..core.edge import Edge
from ..core.node import Node
from .utils import confidence_class_name, now_iso, now_unix

if TYPE_CHECKING:
    from ..extraction.incremental import GraphDelta
    from .store import GraphStore

# Nodes that stand for names, shared between files and kept while referenced.
_SHARED_PREFIXES = ("call::", "stub::")


class DeltaMismatchError(RuntimeError):
    """The stored graph is not the one the difference was computed against."""


def apply_delta(
    store: GraphStore,
    delta: GraphDelta,
    *,
    fragment_key: str,
    fragments: dict[str, tuple[str, bytes]],
    interfaces: dict[str, tuple[str, bytes]],
    revision: str | None,
) -> None:
    """Apply ``delta`` and record the changed files, in one transaction.

    Rows that stay keep their ids and the revision that introduced them.
    Raises ``DeltaMismatchError``, leaving the database untouched, if a row the
    difference relies on is missing.
    """
    conn = store.conn
    with conn:
        for name, (before_end, after_end) in delta.file_extents.items():
            updated = conn.execute(
                "UPDATE nodes SET line_end=? WHERE qualified_name=? AND kind='file' AND line_end IS ?",
                (after_end, name, before_end),
            )
            if updated.rowcount != 1:
                raise DeltaMismatchError(f"file extent changed outside extraction: {name}")
        changed: set[int] = set()
        removed: set[int] = set()
        for name in delta.nodes:
            # A rebuild keeps a placeholder whose calls were all filtered out
            # after resolution; the comparison cannot tell whether it stays.
            node_id = _find_id(conn, name) if name.startswith("call::") else None
            if node_id is not None and not _has_edges(conn, node_id):
                raise DeltaMismatchError(f"placeholder without calls: {name}")
        for name, (node, present) in delta.nodes.items():
            if present:
                assert node is not None
                node_id, wrote = _write_node(conn, name, node, revision)
                if wrote:
                    changed.add(node_id)

        used_before = {name: _is_used(conn, name) for name in delta.linked}

        introduced: dict[tuple[str, str, str, str], str | None] = {}
        for source, target, edge in delta.removed_edges:
            introduced[source, target, edge.kind.value, _properties(edge)] = _delete_edge(
                conn, _require_id(conn, source), _require_id(conn, target), edge,
            )
        for source, target, edge in delta.added_edges:
            key = source, target, edge.kind.value, _properties(edge)
            conn.execute(
                """INSERT INTO edges
                   (src_id, dst_id, kind, confidence, conf_class, properties, valid_from, valid_to)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    _require_id(conn, source), _require_id(conn, target), edge.kind.value,
                    edge.score(), confidence_class_name(edge.confidence), key[3],
                    introduced.get(key) or edge.valid_from or revision, edge.valid_to,
                ),
            )

        for name, was_used in used_before.items():
            if _is_used(conn, name) != was_used or _stand_ins(conn, name) > 1:
                raise DeltaMismatchError(f"document mentions of {name} may move")

        for name, (node, present) in delta.nodes.items():
            if present:
                continue
            node_id = _find_id(conn, name)
            if node_id is None:
                continue
            if not _has_edges(conn, node_id):
                removed.add(node_id)
            elif node is not None:
                if _write_node(conn, name, node, revision)[1]:
                    changed.add(node_id)
            elif not name.startswith(_SHARED_PREFIXES):
                raise DeltaMismatchError(f"removed node is still referenced: {name}")

        stale = [(node_id,) for node_id in changed | removed]
        conn.executemany("DELETE FROM nodes_fts WHERE rowid = ?", stale)
        conn.executemany("DELETE FROM embeddings WHERE node_id = ?", stale)
        conn.executemany("DELETE FROM nodes WHERE id = ?", [(node_id,) for node_id in removed])
        conn.executemany(
            "INSERT INTO nodes_fts (rowid, kind, name, qualified_name) "
            "SELECT id, kind, name, qualified_name FROM nodes WHERE id = ?",
            [(node_id,) for node_id in sorted(changed)],
        )

        indexed_at = int(now_unix())
        conn.executemany(
            "INSERT OR REPLACE INTO file_state (path, hash, indexed_at_unix) VALUES (?, ?, ?)",
            [(path, digest, indexed_at) for path, (digest, _) in fragments.items()],
        )
        for table, rows in (("file_fragments", fragments), ("file_interfaces", interfaces)):
            conn.executemany(
                f"INSERT OR REPLACE INTO {table}(path, key, hash, payload) VALUES (?, ?, ?, ?)",
                [(path, fragment_key, digest, payload) for path, (digest, payload) in rows.items()],
            )
        for name, table in (("node_count", "nodes"), ("edge_count", "edges")):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (name, str(count)))
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES ('last_updated', ?)", (now_iso(),),
        )
    store.refresh_embeddings(changed)


def _find_id(conn: sqlite3.Connection, name: str) -> int | None:
    row = conn.execute("SELECT id FROM nodes WHERE qualified_name = ?", (name,)).fetchone()
    return None if row is None else int(row[0])


def _has_edges(conn: sqlite3.Connection, node_id: int) -> bool:
    return conn.execute(
        "SELECT 1 FROM edges WHERE src_id = ? UNION ALL "
        "SELECT 1 FROM edges WHERE dst_id = ? LIMIT 1",
        (node_id, node_id),
    ).fetchone() is not None


def _is_used(conn: sqlite3.Connection, name: str) -> bool:
    """Whether code refers to the node, so that a rebuild would hold it."""
    node_id = _find_id(conn, name)
    return node_id is not None and conn.execute(
        "SELECT 1 FROM edges WHERE dst_id = ? AND kind != 'mentions' LIMIT 1", (node_id,),
    ).fetchone() is not None


def _stand_ins(conn: sqlite3.Connection, name: str) -> int:
    """Count library stubs that share a stub's name, whose order matters."""
    if not name.startswith("stub::"):
        return 0
    return conn.execute(
        "SELECT COUNT(*) FROM nodes WHERE qualified_name LIKE 'stub::%' "
        "AND qualified_name NOT LIKE 'stub::import::%' "
        "AND name = (SELECT name FROM nodes WHERE qualified_name = ?) COLLATE NOCASE",
        (name,),
    ).fetchone()[0]


def _require_id(conn: sqlite3.Connection, name: str) -> int:
    node_id = _find_id(conn, name)
    if node_id is None:
        raise DeltaMismatchError(f"missing node: {name}")
    return node_id


def _write_node(
    conn: sqlite3.Connection, name: str, node: Node, revision: str | None,
) -> tuple[int, bool]:
    """Insert or update a node, returning its id and whether the row changed."""
    row = conn.execute(
        "SELECT id, kind, name, source_uri, line_start, line_end, properties, source_text "
        "FROM nodes WHERE qualified_name = ?",
        (name,),
    ).fetchone()
    values = (
        node.kind.value, node.name, node.source_uri, node.line_start, node.line_end,
        json.dumps(node.properties), node.source_text,
    )
    if row is None:
        cursor = conn.execute(
            """INSERT INTO nodes
               (kind, name, source_uri, line_start, line_end, properties, source_text,
                qualified_name, valid_from, valid_to)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*values, name, node.valid_from or revision, node.valid_to),
        )
        assert cursor.lastrowid is not None
        return cursor.lastrowid, True
    node_id = int(row[0])
    stored = tuple(row[1:])
    if (stored[:5], json.loads(stored[5] or "{}"), stored[6]) == (
        values[:5], node.properties, values[6],
    ):
        return node_id, False
    conn.execute(
        "UPDATE nodes SET kind=?, name=?, source_uri=?, line_start=?, line_end=?, "
        "properties=?, source_text=? WHERE id=?",
        (*values, node_id),
    )
    return node_id, True


def _properties(edge: Edge) -> str:
    return json.dumps(edge.properties) if edge.properties else "{}"


def _delete_edge(
    conn: sqlite3.Connection, source: int, target: int, edge: Edge,
) -> str | None:
    """Delete one stored row equal to ``edge`` and return its revision."""
    conf_class = confidence_class_name(edge.confidence)
    for row_id, confidence, stored_class, properties, valid_from in conn.execute(
        "SELECT id, confidence, conf_class, properties, valid_from FROM edges "
        "WHERE src_id = ? AND dst_id = ? AND kind = ?",
        (source, target, edge.kind.value),
    ).fetchall():
        if (
            stored_class == conf_class
            and abs(confidence - edge.score()) < 1e-6
            and json.loads(properties or "{}") == edge.properties
        ):
            conn.execute("DELETE FROM edges WHERE id = ?", (row_id,))
            return valid_from
    raise DeltaMismatchError(f"missing {edge.kind.value} edge from node {source} to {target}")
