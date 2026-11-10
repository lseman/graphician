"""Graph merging deduplicates identical facts without dropping distinct evidence."""

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def test_merge_preserves_receivers_confidence_and_self_loops():
    fragment = Graph()
    caller = fragment.add_node(Node.new(NodeKind.FUNCTION, "app::run"))
    target = fragment.add_node(Node.new(NodeKind.FUNCTION, "call::save"))
    for receiver in ("first", "second"):
        fragment.add_edge(caller, target, Edge.ambiguous(EdgeKind.CALLS)
                          .with_property("call_receiver", receiver))
    fragment.add_edge(caller, target, Edge.inferred(EdgeKind.CALLS, 0.7))
    fragment.add_edge(caller, caller, Edge.extracted(EdgeKind.CALLS))
    merged = Graph()
    merged.merge(fragment)
    merged.merge(fragment.clone())
    assert merged.edge_count() == 4
    edges = [edge for _, _, _, edge in merged.edges()]
    assert {edge.properties.get("call_receiver") for edge in edges} >= {"first", "second"}
    assert any(source == target for _, source, target, _ in merged.edges())
