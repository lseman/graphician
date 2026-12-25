"""Durable lexical projections and snapshot-scoped, lazy candidate hydration.

Only the scorer's inputs are persisted. Source bodies and arbitrary properties
are fetched for winning candidates; content/subsequence fallbacks can still
materialize the complete snapshot. Candidate selection is a superset, never a
truncated retrieval policy.
"""
from __future__ import annotations

import hashlib
import math
import sqlite3
import uuid
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Any

from ..analysis.search.vocabulary import (
    _extract_query_identifiers,
    _normalize_identifier,
    _search_tokens,
)
from ..core.graph import Graph
from ..core.id import EdgeId, NodeId
from ..core.node import Node
from ..core.normalize import _normalize_identifier as normalize_name

if TYPE_CHECKING:
    from .connection import StoreConnection




@lru_cache(maxsize=1)
def projection_version() -> str:
    package = Path(__file__).resolve().parent.parent
    digest = hashlib.sha256(b"search-projection-1")
    paths = [Path(__file__), Path(__file__).with_name("search_schema.py"), *sorted((package / "core").glob("*.py")),
             *sorted((package / "analysis/search").glob("*.py"))]
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def ensure_projection(store: StoreConnection) -> None:
    version = projection_version()
    if (store.get_metadata('search_projection_version') == version
            and store.get_metadata('search_projection_generation') is not None):
        return
    # A writer cannot publish a mixture of two node generations. SAVEPOINT also
    # composes with the caller's existing graph-save transaction.
    conn = store.conn
    conn.execute('SAVEPOINT rebuild_search_projection')
    try:
        conn.execute('DELETE FROM search_projection')
        rows = []
        for ordinal, row in enumerate(conn.execute(
            'SELECT id,name,qualified_name,source_uri,kind FROM nodes ORDER BY id'
        )):
            label = normalize_name(row['name']) or row['name'].lower()
            rows.append((row['id'], ordinal, label, label.rstrip('()'),
                         ' '.join(_search_tokens(row['name'])), (row['source_uri'] or '').lower(),
                         normalize_name(row['qualified_name']), str(NodeId(ordinal)).lower(),
                         int(bool(row['source_uri']) and row['source_uri'] != '.' and row['kind'] != 'variable'),
                         len(row['name'])))
        conn.executemany('INSERT INTO search_projection VALUES (?,?,?,?,?,?,?,?,?,?)', rows)
        conn.execute("INSERT OR REPLACE INTO meta VALUES ('search_projection_version', ?)", (version,))
        conn.execute("INSERT OR REPLACE INTO meta VALUES ('search_projection_generation', ?)", (uuid.uuid4().hex,))
        conn.execute('RELEASE rebuild_search_projection')
    except BaseException:
        conn.execute('ROLLBACK TO rebuild_search_projection')
        conn.execute('RELEASE rebuild_search_projection')
        raise


class ProjectionStaleError(RuntimeError):
    """A graph writer published between projection preparation and snapshot."""


# Cache only lexical query inputs, never node bodies, edges, or live readers.
# A generation is published transactionally with each rebuilt projection.
_CANDIDATE_CACHE_SIZE = 8
_MAX_CACHED_CANDIDATES = 2048
_candidate_cache: OrderedDict[tuple[str, str, str], tuple[int, dict[str, float], dict[str, Any]]] = OrderedDict()
_candidate_lock = Lock()
# Keep only the final lexical scores and ordinals, even for very broad queries.
# Source, edges, embeddings, and intent adjustments are always read afresh.
_score_cache: OrderedDict[tuple[str, str, str, int], tuple[tuple[float, NodeId], ...]] = OrderedDict()


class SearchProjection(Graph):
    """Read-only search view; IDs match a canonical full load, including gaps.

    Its private SQLite read transaction pins projection fields, IDF counts and
    lazy node bodies to one generation even when a watcher publishes an update.
    """

    def __init__(self, store: StoreConnection, filename: str, query: str, *, defer_search: bool = False):
        super().__init__()
        self._snapshot = sqlite3.connect(filename)
        self._snapshot.row_factory = sqlite3.Row
        self._snapshot.execute('BEGIN')
        metadata = dict(self._snapshot.execute(
            "SELECT key,value FROM meta WHERE key IN ('search_projection_version','search_projection_generation')"
        ))
        if metadata.get('search_projection_version') != projection_version():
            self._snapshot.close()
            raise ProjectionStaleError()
        self._query = query
        self._decode = store._row_to_node
        self._full: Graph | None = None
        self._candidate_key = (str(Path(filename).resolve()), metadata.get('search_projection_generation', ''), query)
        # Structural edits rebuild the projection. Body-only edits advance a
        # separate generation so they need not rebuild lexical candidates.
        if self._candidate_key[1]:
            latest = self._snapshot.execute(
                'SELECT generation FROM search_content_changes ORDER BY seq DESC LIMIT 1'
            ).fetchone()
            self._content_cache_key = (*self._candidate_key[:2], latest[0] if latest else None)
        self._search_prepared = False
        if defer_search:
            self._total = self._snapshot.execute('SELECT COUNT(*) FROM nodes').fetchone()[0]
        else:
            self._prepare_candidates()

    def _prepare_candidates(self) -> None:
        if self._search_prepared:
            return
        key = self._candidate_key
        generation, query = key[1:]
        with _candidate_lock:
            cached = _candidate_cache.get(key) if generation else None
            if cached is not None:
                _candidate_cache.move_to_end(key)
        if cached is not None:
            self._total, counts, self._scoring_trigram_index = cached
            self._idf_cache = counts.copy()
            self._search_prepared = True
            return
        self._total, counts, rows = self._candidates(query)
        self._idf_cache = counts.copy()
        ids = [NodeId(row['ordinal']) for row in rows]
        fields = {row['ordinal']: tuple(row[key] for key in ('label', 'bare', 'tokens', 'source', 'qname', 'nid'))
                  for row in rows}
        self._scoring_trigram_index = {
            'ids': ids, 'fields': fields,
            'sort_fields': {row['ordinal']: (bool(row['preferred']), row['name_length']) for row in rows},
            'node_texts': ['\x00'.join(fields[nid.value]) for nid in ids],
            'postings': {}, 'set_cache': {},
        }

        if generation and len(rows) <= _MAX_CACHED_CANDIDATES and len(query) <= 4096:
            with _candidate_lock:
                _candidate_cache[key] = (self._total, counts, self._scoring_trigram_index)
                _candidate_cache.move_to_end(key)
                while len(_candidate_cache) > _CANDIDATE_CACHE_SIZE:
                    _candidate_cache.popitem(last=False)

        self._search_prepared = True

    def _candidates(self, query: str) -> tuple[int, dict[str, float], list[sqlite3.Row]]:
        total = self._snapshot.execute('SELECT COUNT(*) FROM nodes').fetchone()[0]
        terms = list(dict.fromkeys(_extract_query_identifiers(query) or [
            term for term in _normalize_identifier(query).split() if len(term) > 1
        ]))
        predicates, parameters = [], []
        for term in terms:
            predicates.append('(instr(label,?) OR instr(tokens,?) OR instr(source,?) OR instr(qname,?) OR instr(nid,?))')
            parameters.extend([term] * 5)
        rows = self._snapshot.execute(
            'SELECT * FROM search_projection WHERE ' + (' OR '.join(predicates) or '0') + ' ORDER BY ordinal',
            parameters,
        ).fetchall()
        # The candidate predicate includes every label and source match.
        # Count document frequencies here instead of rescanning the entire
        # projection in SQLite once per query term.
        frequencies = dict.fromkeys(terms, 0)
        for row in rows:
            label, source = row["label"], row["source"]
            for term in terms:
                if term in label or term in source:
                    frequencies[term] += 1
        counts = {term: math.log(1 + total / max(count, 1))
                  for term, count in frequencies.items()}
        return total, counts, rows

    def for_query(self, query: str) -> Graph:
        if query != self._query:
            self.nodes()
            assert self._full is not None
            return self._full
        return self

    def task_scores(self, query: str, limit: int) -> list[tuple[float, NodeId]]:
        from ..analysis.search.trigram_index import task_candidate_scores

        key = (*self._candidate_key, limit)
        cacheable = bool(key[1]) and query == self._query and len(query) <= 4096 and limit <= 512
        if cacheable:
            with _candidate_lock:
                cached = _score_cache.get(key)
                if cached is not None:
                    _score_cache.move_to_end(key)
                    return list(cached)
        self._prepare_candidates()
        scores = task_candidate_scores(self, query, limit)
        if cacheable:
            with _candidate_lock:
                _score_cache[key] = tuple(scores)
                _score_cache.move_to_end(key)
                while len(_score_cache) > _CANDIDATE_CACHE_SIZE:
                    _score_cache.popitem(last=False)
        return scores

    def node_count(self) -> int:
        return self._total

    def node(self, id: NodeId) -> Node | None:
        if self._full is not None:
            return self._full.node(id)
        if id.value not in self._nodes:
            row = self._snapshot.execute(
                'SELECT n.*,p.label,p.qname FROM nodes n JOIN search_projection p ON p.node_id=n.id '
                'WHERE p.ordinal=?', (id.value,),
            ).fetchone()
            if row is None:
                return None
            node = self._decode(row)
            node.normalized_name = row['label']
            node.normalized_qname = row['qname']
            self._nodes[id.value] = node
        return self._nodes[id.value]

    def find_by_qname(self, qname: str) -> NodeId | None:
        if self._full is not None:
            return self._full.find_by_qname(qname)
        row = self._snapshot.execute(
            'SELECT p.ordinal FROM nodes n JOIN search_projection p ON p.node_id=n.id WHERE n.qualified_name=?',
            (qname,),
        ).fetchone()
        return NodeId(row[0]) if row else None

    def find_by_name(self, name: str) -> list[NodeId]:
        rows = self._snapshot.execute(
            'SELECT p.ordinal FROM nodes n JOIN search_projection p ON p.node_id=n.id '
            'WHERE n.name=? ORDER BY p.ordinal', (name,),
        )
        return [NodeId(row[0]) for row in rows]

    def content_changes_since(self, generation: str | None) -> list[NodeId] | None:
        """Return changed ordinals, or None if the bounded journal cannot bridge snapshots."""
        changes = self._snapshot.execute(
            'SELECT seq, generation, node_id FROM search_content_changes ORDER BY seq DESC'
        ).fetchall()
        changed = set()
        for row in changes:
            if row["generation"] == generation:
                break
            changed.add(row["node_id"])
        else:
            if generation is not None or not changes or changes[-1]["seq"] != 1:
                return None
        return [NodeId(row[0]) for row in self._snapshot.execute(
            'SELECT ordinal FROM search_projection WHERE node_id IN ('
            + ','.join('?' for _ in changed) + ')', tuple(changed),
        )]

    def nodes(self):
        if self._full is None:
            self._full = Graph()
            for row in self._snapshot.execute('SELECT * FROM nodes ORDER BY id'):
                self._full.add_node(self._decode(row))
        return self._full.nodes()

    def close(self) -> None:
        self._snapshot.close()

    def __del__(self):
        snapshot = getattr(self, '_snapshot', None)
        if snapshot is not None:
            snapshot.close()


class NeighborhoodProjection(SearchProjection):
    """Query snapshot with on-demand edges for context and impact traversal.

    Dense IDs and neighbor order match a full canonical graph load. This view
    never enters the process graph cache; its transaction ends with the request.
    """

    def __init__(self, store: StoreConnection, filename: str, query: str):
        super().__init__(store, filename, query, defer_search=True)
        self._decode_edge = store._edge_row_to_edge

    def _neighbors(self, node: NodeId, outgoing: bool):
        owner, other = ("src_id", "dst_id") if outgoing else ("dst_id", "src_id")
        rows = self._snapshot.execute(
            f"SELECT e.*,p.ordinal FROM edges e "
            f"JOIN search_projection p ON p.node_id=e.{other} "
            f"WHERE e.{owner}=(SELECT node_id FROM search_projection WHERE ordinal=?) "
            "ORDER BY e.id", (node.value,),
        )
        for row in rows:
            yield NodeId(row["ordinal"]), self._decode_edge(row)

    def out_neighbors(self, node: NodeId):
        return self._neighbors(node, True)

    def in_neighbors(self, node: NodeId):
        return self._neighbors(node, False)

    def edge_count(self) -> int:
        return self._snapshot.execute(
            "SELECT COUNT(*) FROM edges e "
            "JOIN search_projection s ON s.node_id=e.src_id "
            "JOIN search_projection d ON d.node_id=e.dst_id"
        ).fetchone()[0]

    def edges(self):
        rows = self._snapshot.execute(
            "SELECT e.*,s.ordinal AS source,d.ordinal AS target FROM edges e "
            "JOIN search_projection s ON s.node_id=e.src_id "
            "JOIN search_projection d ON d.node_id=e.dst_id ORDER BY e.id"
        )
        for ordinal, row in enumerate(rows):
            yield EdgeId(ordinal), NodeId(row["source"]), NodeId(row["target"]), self._decode_edge(row)
