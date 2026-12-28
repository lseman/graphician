import json

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser
from graphician.persistence.store import GraphStore


def test_diff_and_community_caps_are_per_collection_and_opt_in(tmp_path, capsys):
    db, other = tmp_path / "g.db", tmp_path / "other.db"
    graph = Graph()
    for i in range(3):
        a, b = [graph.add_node(Node.new(NodeKind.FUNCTION, f"{i}::{key}")) for key in "ab"]
        graph.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    with GraphStore(db) as store:
        store.create_snapshot("old", Graph())
        store.create_snapshot("new", graph)
        store.save_graph(graph)
    with GraphStore(other) as store:
        store.save_graph(Graph())

    def run(command, *args):
        parsed = create_parser().parse_args(["--db", str(db), command, *args])
        getattr(cli, "cmd_" + command.replace("-", "_"))(parsed)
        return json.loads(capsys.readouterr().out)

    for command in (("graph-diff", "old", "new"), ("snapshot-diff", str(other), str(db))):
        assert len(run(*command)["added_nodes"]) == 6
        limited = run(*command, "--top", "1")
        assert len(limited["added_nodes"]) == len(limited["added_edges"]) == 1
    report = run("communities", "--top", "1")
    assert len(report["communities"]) == 1
    assert report["community_count"] == 3
