import json
from unittest.mock import Mock

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser


def test_architecture_detail_bounds_both_rankings(monkeypatch, capsys):
    graph = Graph()
    nodes = [
        graph.add_node(Node.new(NodeKind.FUNCTION, f"app::fn{i}").with_source("app.py", 1, 5))
        for i in range(45)
    ]
    for i, node in enumerate(nodes):
        graph.add_edge(node, nodes[i - 1], Edge.extracted(EdgeKind.CALLS))
    store = Mock()
    store.load_graph.return_value = graph
    monkeypatch.setattr(cli, "_load_store", lambda args: store)
    for detail, size in (("minimal", 5), ("standard", 10), ("full", 40)):
        args = create_parser().parse_args(["architecture", "--include-synthetic", "--detail-level", detail])
        cli.cmd_architecture(args)
        result = json.loads(capsys.readouterr().out)
        assert len(result["top_hubs"]) == len(result["top_god_nodes"]) == size
        assert result["node_count"] == len(nodes)
