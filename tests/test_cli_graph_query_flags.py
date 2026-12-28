import json

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser
from graphician.persistence.store import GraphStore


@pytest.fixture
def run(tmp_path, capsys):
    db = tmp_path / "g.db"
    graph = Graph()
    a, b, c, d = [graph.add_node(Node.new(NodeKind.FUNCTION, name))
                  for name in ("first", "second", "third", "fourth")]
    for src, dst in ((a, b), (b, c), (c, d)):
        graph.add_edge(src, dst, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(a, c, Edge.extracted(EdgeKind.MENTIONS))
    with GraphStore(db) as store:
        store.save_graph(graph)

    def invoke(name, *args):
        parsed = create_parser().parse_args(["--db", str(db), name, *args])
        getattr(cli, "cmd_" + name.replace("-", "_"))(parsed)
        return json.loads(capsys.readouterr().out)

    return invoke


def test_structural_paths_skip_semantic_shortcuts(run):
    def lengths(*options):
        return sorted(len(p["nodes"]) for p in run("paths", "first", "third", *options)["paths"])

    assert lengths() == [2, 3]
    assert lengths("--structural-only") == [3]


def test_seed_personalizes_page_rank(run):
    def scores(seed):
        return run("god-nodes", "--seed", seed)["god_nodes"]

    assert scores("first") != scores("fourth")
    with pytest.raises(SystemExit, match="unknown"):
        scores("unknown")


def test_counterfactual_walks_only_requested_direction_and_depth(run):
    def affected(direction, depth):
        result = run("counterfactual", "second", "--direction", direction, "--max-depth", str(depth))
        return set(result["affected_nodes"])

    assert affected("in", 1) == {"first"}
    assert affected("out", 1) == {"third"}
    assert affected("out", 2) == {"third", "fourth"}
    assert affected("both", 0) == set()
