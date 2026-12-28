from graphician.analysis.diff import graph_diff
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind


def test_diff_preserves_head_order_for_modified_nodes_and_communities():
    names = [f"module::f{i}" for i in range(32)]
    base, head = Graph(), Graph()
    for name in reversed(names):
        base.add_node(Node.new(NodeKind.FUNCTION, name))
    for name in names:
        head.add_node(Node.new(NodeKind.FUNCTION, name).with_property("community", "new"))

    result = graph_diff(base, head)
    for section in ("modified_nodes", "community_changes"):
        assert [row["qualified_name"] for row in result[section]] == names
