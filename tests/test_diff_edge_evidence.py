from graphician.analysis.diff import graph_diff
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def snapshot(*links):
    graph = Graph()
    source, target = [graph.add_node(Node.new(NodeKind.FUNCTION, name)) for name in ("aa", "bb")]
    for score, alias in links:
        edge = Edge.inferred(EdgeKind.CALLS, score)
        edge.properties["metadata"] = {"names": [alias]}
        graph.add_edge(source, target, edge)
    return graph


def test_diff_retains_exact_evidence_regardless_of_order_and_multiplicity():
    low, high, alias = (0.3, "a"), (0.9, "a"), (0.9, "b")
    before = snapshot(low, high, alias, high)
    after = snapshot(alias, high)
    removed = graph_diff(before, after)["removed_edges"]
    assert [row["id"] for row in removed] == [0, 3]
    assert graph_diff(after, before)["added_edges"] == removed
    assert graph_diff(snapshot(low, high), snapshot(high))["removed_edges"][0]["id"] == 0


def test_metadata_changes_keep_structural_identity():
    before = snapshot((0.3, "a"), (0.9, "a"))
    after = snapshot((0.9, "a"), (0.5, "b"))
    assert not any(graph_diff(before, after).values())
