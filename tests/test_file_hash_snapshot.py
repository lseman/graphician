"""Explicit empty file snapshots clear hashes; omitted snapshots preserve them."""

import pytest

from graphician.core import Graph
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("native", [True])
def test_full_save_distinguishes_empty_hash_snapshot_from_omitted(tmp_path, monkeypatch, native):
    with GraphStore(tmp_path / "index.db") as store:
        store.save_graph(Graph(), {"deleted.ts": "old-hash"})
        store.save_graph(Graph())
        assert store.get_file_hashes() == {"deleted.ts": "old-hash"}
        store.save_graph(Graph(), {})
        assert store.get_file_hashes() == {}
