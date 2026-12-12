"""The cold-search projection must retain full hybrid search semantics."""

import json
import subprocess
import sys

import pytest

from graphician.analysis.search import hybrid_search
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.persistence.embeddings.local import DEFAULT_EMBEDDING_MODEL, semantic_embedding
from graphician.persistence.store import GraphStore


def write_graph(path, embeddings=False):
    graph = Graph()
    discarded = graph.add_node(Node.new(NodeKind.FUNCTION, "discarded"))
    graph.remove_node(discarded)
    function = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::rotate_keys")
                              .with_source("app.py", 2, 5)
                              .with_source_text('def rotate_keys():\n    """Renew encryption secrets."""\n    return 1'))
    caller = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::run")
                            .with_source("app.py", 7, 8).with_source_text("def run(): return rotate_keys()"))
    graph.add_edge(caller, function, Edge.extracted(EdgeKind.CALLS))
    with GraphStore(path) as store:
        store.save_graph(graph)
        if embeddings:
            store.save_embeddings(DEFAULT_EMBEDDING_MODEL,
                                  {node.qualified_name: semantic_embedding(node.source_text or node.name)
                                   for _, node in graph.nodes()})


@pytest.mark.parametrize("embeddings", [False, True])
def test_search_view_matches_full_graph_for_every_retrieval_channel(tmp_path, embeddings):
    path = tmp_path / "graph.db"
    write_graph(path, embeddings)
    with GraphStore(path) as store:
        full, search = store.load_graph(), store.load_search_graph()
        assert full.edge_count() == 1
        assert search.edge_count() == 0
        assert [(nid, vars(node)) for nid, node in full.nodes()] == [
            (nid, vars(node)) for nid, node in search.nodes()
        ]
        for query in ("rotate_keys", "renew encryption secrets", "rtky", "zz_missing", "", "2"):
            for limit in (0, 1, 10):
                assert hybrid_search(search, query, limit=limit, store=store) == hybrid_search(
                    full, query, limit=limit, store=store)


@pytest.mark.parametrize("db_flag", ["--db", "-d"])
def test_search_entrypoint_matches_full_graph_and_skips_extraction_imports(tmp_path, db_flag):
    path = tmp_path / "graph.db"
    write_graph(path)
    with GraphStore(path) as store:
        expected = hybrid_search(store.load_graph(), "rotate_keys", intent="lookup", limit=1, store=store)
    script = ("import sys; from graphician.interfaces.entrypoint import main; main(); "
              "assert 'graphician.interfaces.cli' not in sys.modules; "
              "assert 'graphician.extraction.pipeline' not in sys.modules")
    result = subprocess.run([
        sys.executable, "-c", script, db_flag, str(path), "search", "rotate_keys",
        "--intent", "lookup", "--limit", "1",
    ], check=True, capture_output=True, text=True)
    assert json.loads(result.stdout) == expected
