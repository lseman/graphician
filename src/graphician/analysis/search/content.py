"""Cached BM25 retrieval over extracted source bodies and docstrings."""

from __future__ import annotations

import re
import sqlite3
import threading

from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import NodeKind
from .vocabulary import _extract_query_identifiers

_CODE_KINDS = frozenset({
    NodeKind.FILE, NodeKind.MODULE, NodeKind.CLASS, NodeKind.FUNCTION,
    NodeKind.METHOD, NodeKind.TRAIT, NodeKind.IMPL, NodeKind.TYPE,
})
_CAMEL_WORD = re.compile(r"([a-z0-9])([A-Z])")
_ACRONYM_WORD = re.compile(r"([A-Z])([A-Z][a-z])")


def _split_words(text: str) -> str:
    """Expose camelCase words while retaining literals and source prose."""
    return _CAMEL_WORD.sub(r"\1 \2", _ACRONYM_WORD.sub(r"\1 \2", text))


class _ContentIndex:
    """An immutable in-memory FTS index; queries may run on worker threads."""

    def __init__(self, graph: Graph):
        self._lock = threading.Lock()
        self._connection = sqlite3.connect(":memory:", check_same_thread=False)
        try:
            self._connection.execute('''CREATE VIRTUAL TABLE code_search USING fts5(
                name, path, body,
                tokenize = "porter unicode61 separators '_' remove_diacritics 1"
            )''')
            with self._connection:
                self._connection.executemany(
                    "INSERT INTO code_search(rowid, name, path, body) VALUES (?, ?, ?, ?)",
                    ((nid.value, _split_words(node.name), _split_words(node.source_uri or ""),
                      _split_words((node.source_text or "") + "\n"
                                   + str(node.properties.get("leading_comments", ""))))
                     for nid, node in graph.nodes()
                     if node.kind in _CODE_KINDS and node.source_uri and node.source_uri != "."
                     and not node.qualified_name.startswith(("call::", "stub::", "type::"))
                     and not node.properties.get("_stub")),
                )
        except sqlite3.Error:
            self._connection.close()
            raise

    def search(self, query: str, limit: int) -> list[tuple[NodeId, float]]:
        terms = list(dict.fromkeys(_extract_query_identifiers(_split_words(query))))
        if not terms or limit <= 0:
            return []
        # Each term is a quoted literal; FTS syntax in user input is never
        # interpreted as an operator. Porter stemming applies equally to both
        # queries and documents, without maintaining a hand-written synonym list.
        literals = ['"' + term.replace('"', '""') + '"' for term in terms]
        sql = ("SELECT rowid, bm25(code_search, 4.0, 1.0, 1.0) AS score "
               "FROM code_search WHERE code_search MATCH ? ORDER BY score, rowid LIMIT ?")
        with self._lock:
            complete = self._connection.execute(sql, (" AND ".join(literals), limit)).fetchall()
            partial = (self._connection.execute(sql, (" OR ".join(literals), limit)).fetchall()
                       if len(complete) < limit and len(terms) > 1 else [])
        # Complete term coverage takes precedence over isolated name matches.
        # Bound BM25 within each tier to keep the scores ordered consistently.
        seen = set()
        results = []
        for full_match, rows in ((True, complete), (False, partial)):
            for nid, score in rows:
                if nid in seen:
                    continue
                seen.add(nid)
                relevance = max(0.0, -score)
                results.append((NodeId(nid), int(full_match) + relevance / (1 + relevance)))
                if len(results) >= limit:
                    return results
        return results

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __del__(self) -> None:
        connection = getattr(self, "_connection", None)
        if connection is not None:
            connection.close()


def content_search(graph: Graph, query: str, limit: int = 100) -> list[tuple[NodeId, float]]:
    """Reuse the source index until a graph mutation invalidates it."""
    if not query.strip() or limit <= 0 or not _extract_query_identifiers(_split_words(query)):
        return []
    index = getattr(graph, "_content_search_index", None)
    if index is None:
        index = _ContentIndex(graph)
        graph.__dict__["_content_search_index"] = index
    return index.search(query, limit)
