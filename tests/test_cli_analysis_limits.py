import json
from unittest.mock import Mock

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser


@pytest.mark.parametrize(("command", "key"), [
    ("large-functions", "large_functions"),
    ("cycles", "cycles"),
    ("articulation", "articulation_points"),
    ("bridge-nodes", "bridge_nodes"),
    ("god-nodes", "god_nodes"),
])
def test_analysis_top_caps_results(monkeypatch, capsys, command, key):
    graph = Graph()
    nodes = [
        graph.add_node(Node.new(NodeKind.FUNCTION, f"app::fn{i}")
                       .with_source("app.py", 1, 151).with_property("line_count", 150))
        for i in range(8)
    ]
    for i in range(7):
        graph.add_edge(nodes[i], nodes[i + 1], Edge.extracted(EdgeKind.CALLS))
        if i % 2 == 0:
            graph.add_edge(nodes[i + 1], nodes[i], Edge.extracted(EdgeKind.CALLS))
    store = Mock()
    store.load_graph.return_value = graph
    monkeypatch.setattr(cli, "_load_store", lambda args: store)
    handler = getattr(cli, "cmd_" + command.replace("-", "_"))
    for top in (2, 1, 0):
        handler(create_parser().parse_args([command, "--top", str(top)]))
        result = json.loads(capsys.readouterr().out)
        assert len(result[key]) == top
        if command != "god-nodes":
            assert result["total"] > 2


def test_motif_limit_reaches_matcher(monkeypatch):
    store = Mock()
    monkeypatch.setattr(cli, "_load_store", lambda args: store)
    matcher = Mock(return_value={})
    monkeypatch.setattr(cli, "_motifs", matcher)
    cli.cmd_motifs(create_parser().parse_args(["motifs", "--limit", "7"]))
    assert matcher.call_args.args[1]["limit"] == 7
