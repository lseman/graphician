import pytest

from graphician.core import Graph, Node, NodeKind


@pytest.mark.parametrize("search_names", [False, True])
def test_clone_applies_same_normalization_to_new_nodes(search_names):
    original = Graph(search_names=search_names)
    clone = original.clone()
    node = Node.new(NodeKind.FUNCTION, "module::SomeFunction")
    clone.add_node(node)
    assert (node.normalized_name is not None) == search_names
    assert (getattr(node, "normalized_qname", None) is not None) == search_names
    assert original.node_count() == 0
