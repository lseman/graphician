import json

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser
from graphician.persistence.store import GraphStore


def test_gaps_top_overrides_json_limit(tmp_path, capsys):
    db = tmp_path / "graph.db"
    graph = Graph()
    for name in ("first", "second", "third"):
        graph.add_node(Node.new(NodeKind.FUNCTION, name))
    with GraphStore(db) as store:
        store.save_graph(graph)

    parser = create_parser()
    for flags, count in [([], 2), (["--top", "1"], 1)]:
        args = parser.parse_args(["--db", str(db), "gaps", "--params", '{"limit":2}', *flags])
        cli.cmd_generic_operation(args)
        assert len(json.loads(capsys.readouterr().out)["hits"]) == count
