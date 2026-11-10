"""Bounded source context supports directed, typed graph neighborhoods."""

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _minimal_context


@pytest.mark.parametrize("direction,expected", [
    ("out", {"root", "callee"}), ("in", {"root", "caller"}),
    ("both", {"root", "callee", "caller"}),
])
def test_context_direction_and_edge_kind_filter(direction, expected):
    graph = Graph()
    ids = {name: graph.add_node(Node.new(NodeKind.FUNCTION, name).with_source_text(name + "()"))
           for name in ("root", "callee", "caller", "container")}
    graph.add_edge(ids["root"], ids["callee"], Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(ids["caller"], ids["root"], Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(ids["container"], ids["root"], Edge.extracted(EdgeKind.DEFINES))
    graph.add_edge(ids["root"], ids["callee"], Edge.extracted(EdgeKind.DEFINES))
    result = _minimal_context(graph, {"target": "root", "direction": direction,
                                     "edge_kinds": ["calls"], "max_hops": 1, "include_source": True})
    assert {node["qualified_name"] for node in result["nodes"]} == expected
    assert all(edge["kind"] == "calls" for edge in result["edges"])
    assert all(edge["source"] in expected and edge["target"] in expected for edge in result["edges"])
    assert all(node["source_text"] == node["name"] + "()" for node in result["nodes"])
    empty = _minimal_context(graph, {"target": "root", "edge_kinds": []})
    assert [node["qualified_name"] for node in empty["nodes"]] == ["root"]
    assert empty["edges"] == []


@pytest.mark.parametrize("params", [{"direction": "bad"}, {"edge_kinds": "calls"},
                                     {"edge_kinds": ["not_an_edge"]}])
def test_context_rejects_invalid_traversal_filters(params):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "root"))
    with pytest.raises(ValueError):
        _minimal_context(graph, {"target": "root", **params})
