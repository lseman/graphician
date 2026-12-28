import json

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser
from graphician.persistence.store import GraphStore


def test_dedup_threshold_and_community_boost_control_preview(tmp_path, capsys):
    db = tmp_path / "graph.db"
    graph = Graph()
    first, second = [
        graph.add_node(Node.new(NodeKind.CONCEPT, f"docs::{name}"))
        for name in ("request_handler", "request_handlers")
    ]
    graph.add_edge(first, second, Edge.extracted(EdgeKind.MENTIONS))
    with GraphStore(db) as store:
        store.save_graph(graph)

    parser = create_parser()
    for threshold, boost, expected in [(0.92, 0, 1), (1, 0, 0), (1, 0.05, 1)]:
        args = parser.parse_args([
            "--db", str(db), "dedup", "--threshold", str(threshold), "--community-boost", str(boost),
        ])
        cli.cmd_generic_operation(args)
        assert json.loads(capsys.readouterr().out)["merges"] == expected

    args = parser.parse_args(["--db", str(db), "dedup", "--threshold", "nan"])
    cli.cmd_generic_operation(args)
    assert "threshold" in json.loads(capsys.readouterr().out)["error"]
