"""Query freshness includes extractor compatibility, not just source bytes."""


import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli import git as repository_git
from graphician.interfaces.cli.response import tool_response, tool_response_cached
from graphician.persistence.store import GraphStore


def indexed_project(tmp_path, token):
    root = tmp_path / "project"
    root.mkdir()
    (root / "main.py").write_text("def run(): pass\n")
    database = tmp_path / "graph.db"
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::main.py::run").with_source("main.py", 1, 1))
    with GraphStore(database) as store:
        store.save_graph(graph, repository_git.collect_file_hashes(root))
        store.set_metadata("repository_root", str(root))
        if token is not None:
            store.set_metadata("extraction_fingerprint", token)
    return root, database


@pytest.mark.parametrize("token", [None, "older-extractor", "current-extractor"])
@pytest.mark.parametrize("changed_source", [False, True])
def test_extraction_changes_cannot_be_reported_as_fresh(tmp_path, monkeypatch, token, changed_source):
    monkeypatch.setattr(repository_git, "extraction_fingerprint", lambda: "current-extractor")
    root, database = indexed_project(tmp_path, token)
    if changed_source:
        (root / "main.py").write_text("def run(): return 1\n")
    with GraphStore(database) as store:
        report = repository_git.graph_freshness(store)
    expected = "stale" if token != "current-extractor" else "dirty" if changed_source else "fresh"
    assert report["state"] == expected
    assert report["changes"]["modified"] == int(changed_source)
    assert report["extraction"]["requires_rebuild"] is (token != "current-extractor")
    assert report["extraction"]["indexed_fingerprint"] == token


@pytest.mark.parametrize("query", [tool_response, tool_response_cached])
@pytest.mark.parametrize("token", [None, "older-extractor", "current-extractor"])
def test_queries_report_incompatible_indexes_without_reading_repository_files(tmp_path, monkeypatch, query, token):
    monkeypatch.setattr(repository_git, "extraction_fingerprint", lambda: "current-extractor")
    _, database = indexed_project(tmp_path, token)

    def unexpected_walk(_root):
        raise AssertionError("ordinary queries must not walk repository files")

    monkeypatch.setattr(repository_git, "collect_file_hashes", unexpected_walk)
    report = query(str(database), "status", {"no_hints": True})
    if token == "current-extractor":
        assert "_index" not in report
    else:
        assert report["_index"] == {"extraction_state": "missing" if token is None else "changed",
                                    "requires_rebuild": True}
    with GraphStore(database) as store:
        store.set_metadata("extraction_fingerprint", "current-extractor")
    assert "_index" not in query(str(database), "status", {"no_hints": True})
