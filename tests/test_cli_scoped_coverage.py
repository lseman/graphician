import json

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser
from graphician.interfaces.cli.response import temporal
from graphician.persistence.store import GraphStore


def test_coverage_scopes_counts_without_losing_indirect_test_edges(tmp_path, capsys, monkeypatch):
    graph = Graph()
    test = graph.add_node(Node.new(NodeKind.FUNCTION, "test").with_property("is_test", True))
    a, b, _ = [graph.add_node(Node.new(NodeKind.FUNCTION, f"mod::{name}")) for name in "abc"]
    graph.add_edge(test, a, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    db = tmp_path / "g.db"
    with GraphStore(db) as store:
        store.save_graph(graph)

    def coverage(*args):
        cli.cmd_test_coverage(create_parser().parse_args(["--db", str(db), "test-coverage", *args]))
        return json.loads(capsys.readouterr().out)

    assert coverage()["tested_count"] == 2
    result = coverage("mod::b")
    assert result["tested_count"] == result["indirectly_tested_count"] == 1
    assert result["untested_count"] == 0
    assert coverage("c")["coverage"] == 0
    with pytest.raises(SystemExit, match="missing"):
        coverage("missing")
    changes = {"changed_symbols": [{"qualified_name": "mod::c"}]}
    monkeypatch.setattr(temporal, "analysis_for_params", lambda *_: changes)
    assert coverage("--base", "HEAD")["tested_count"] == 0
    assert coverage("b", "--base", "HEAD")["tested_count"] == 0
    assert coverage("c", "--base", "HEAD")["untested_count"] == 1
