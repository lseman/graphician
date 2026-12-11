"""Per-file extraction results, kept so updates resolve from a clean start.

A fragment is what one file contributes before any repository-wide pass: its
symbols and its still-unresolved calls. Resolution rewrites those edges, so an
update that reused a resolved graph could differ from a clean build. Replaying
saved fragments for unchanged files avoids that without parsing them again.

Fragments are stored as compressed JSON; a database is never unpickled.
"""

from __future__ import annotations

import json
import zlib
from dataclasses import dataclass, field

from ..core.graph import Graph
from ..persistence.utils import graph_from_payload, graph_to_payload


def encode_fragment(graph: Graph) -> bytes:
    """Serialize a fragment. Call before merging, which shares its nodes."""
    text = json.dumps(graph_to_payload(graph), separators=(",", ":"))
    return zlib.compress(text.encode(), level=1)


def decode_fragment(payload: bytes, *, search_names: bool = True) -> Graph:
    """Restore a fragment. Skip ``search_names`` for graphs that are never searched."""
    return graph_from_payload(json.loads(zlib.decompress(payload)), search_names=search_names)


@dataclass
class FragmentCache:
    """Fragments keyed by repository-relative path and content hash."""

    stored: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    added: dict[str, tuple[str, bytes]] = field(default_factory=dict)

    def has(self, path: str, content_hash: str) -> bool:
        entry = self.stored.get(path)
        return entry is not None and entry[0] == content_hash

    def get(self, path: str, content_hash: str) -> Graph | None:
        return decode_fragment(self.stored[path][1]) if self.has(path, content_hash) else None

    def put(self, path: str, content_hash: str, payload: bytes) -> None:
        self.added[path] = (content_hash, payload)
