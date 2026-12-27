"""Mutation and ordering contracts for native context retrieval."""
import copy
import pickle

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _minimal_context


def warm(graph, name, expected):
    for _ in range(4):
        assert graph.find_by_name(name) == expected


def test_index_is_independent_of_edges_and_preserves_order_after_mutations():
    g = Graph()
    a, b, c = [g.add_node(Node.new(NodeKind.FUNCTION, f"{p}::f")) for p in "abc"]
    warm(g, "f", [a, b, c])
    index = g._name_index
    assert index is not None and g._native_snapshot is None
    g.add_edge(a, c, Edge.extracted(EdgeKind.CALLS))
    assert g.find_by_name("f") == [a, b, c]
    assert g._name_index is index
    g.remove_node(b)
    d = g.add_node(Node.new(NodeKind.FUNCTION, "d::f"))
    warm(g, "f", [a, c, d])
    g.rename_node(a, "a::other", "other")
    warm(g, "f", [c, d])
    g.rename_node(d, "c::f", "f")
    warm(g, "f", [c])
    g.extend_nodes([Node.new(NodeKind.FUNCTION, "e::f")])
    warm(g, "f", [c, g.find_by_qname("e::f")])


def test_direct_rename_shared_nodes_and_copies():
    shared = Node.new(NodeKind.METHOD, "A::méthode")
    left, right = Graph(), Graph()
    a = left.add_node(shared)
    b = right.add_node(shared)
    for graph in (left, right):
        warm(graph, "méthode", [a])
    copies = [left.clone(), copy.deepcopy(left), pickle.loads(pickle.dumps(left))]
    shared.name = "renamed"
    assert left.find_by_name("méthode") == []
    assert right.find_by_name("renamed") == [b]
    for graph in copies:
        warm(graph, "méthode", [a])
        assert graph.find_by_name("renamed") == []


def test_later_call_wins_over_parallel_import_and_truncated_placeholders():
    graph = Graph()
    root = graph.add_node(Node.new(NodeKind.FUNCTION, "root"))
    for i in range(20):
        stub = graph.add_node(Node.new(NodeKind.FUNCTION, f"call::f{i}"))
        graph.add_edge(root, stub, Edge.ambiguous(EdgeKind.CALLS))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    graph.add_edge(root, target, Edge.extracted(EdgeKind.IMPORTS))
    graph.add_edge(root, target, Edge.extracted(EdgeKind.CALLS))
    result = _minimal_context(graph, {"target": "root", "limit": 2, "max_edges": 1, "mode": "implement"})
    assert [node["name"] for node in result["nodes"]] == ["root", "target"]
    assert [edge["kind"] for edge in result["edges"]] == ["calls"]
    assert "node_limit" in result["truncation_reasons"]
