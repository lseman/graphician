from __future__ import annotations

import pytest

from graphician.analysis import call_resolution_stats
from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind
from graphician.extraction.library_stubs import (
    resolve_library_stubs,
    resolve_library_stubs_batch,
)


@pytest.mark.parametrize(
    ("source_uri", "expected_stub"),
    [
        ("src/app.py", "stub::python::list"),
        ("src/lib.rs", "stub::rust::Vec"),
        ("src/app.ts", "stub::javascript::URLSearchParams"),
        ("src/app.cpp", "stub::cpp::string"),
    ],
)
def test_stub_resolution_respects_caller_language(
    source_uri: str, expected_stub: str
) -> None:
    graph = Graph()
    caller = graph.add_node(
        Node.new(NodeKind.FUNCTION, f"{source_uri}::run").with_source(source_uri, 1, 2)
    )
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::append"))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS).with_property("call_receiver", expected_stub.rsplit("::", 1)[-1]))

    assert resolve_library_stubs(graph) == 1
    stub = graph.find_by_qname(expected_stub)
    assert stub is not None
    assert graph.find_by_qname("call::append") is None
    assert [(target, edge.kind) for target, edge in graph.out_neighbors(caller)] == [
        (stub, EdgeKind.CALLS)
    ]
    assert call_resolution_stats(graph)["rate"] == 1.0
    assert resolve_library_stubs(graph) == 0


def test_stub_batch_statistics_count_edges_and_actual_rewrites() -> None:
    graph = Graph()
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::append"))
    for index in range(2):
        caller = graph.add_node(
            Node.new(NodeKind.FUNCTION, f"pkg::caller_{index}").with_source(
                f"pkg/file_{index}.py", 1, 2
            )
        )
        graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))

    assert resolve_library_stubs_batch(graph) == {
        "operation": "library_stubs",
        "total_unresolved": 2,
        "resolved": 2,
        "unresolved_remaining": 0,
        "resolution_rate": 1.0,
    }


@pytest.mark.parametrize("source_uri", [None, "unknown.java", "README.md"])
def test_stub_resolution_does_not_guess_an_unknown_caller_language(source_uri):
    graph = Graph()
    node = Node.new(NodeKind.FUNCTION, "owner")
    if source_uri:
        node = node.with_source(source_uri, 1, 2)
    caller = graph.add_node(node)
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::append"))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    assert resolve_library_stubs(graph) == 0
    assert next(iter(graph.out_neighbors(caller)))[0] == placeholder
    assert graph.node_count() == 2


def test_stub_creation_keeps_same_named_types_distinct_across_languages():
    from graphician.extraction.library_stubs import _create_stub_node

    graph = Graph()
    python = _create_stub_node(graph, "list", "python")
    cpp = _create_stub_node(graph, "list", "cpp")
    assert python != cpp
    assert graph.node(python).source_uri == "<python-stdlib:list>"
    assert graph.node(cpp).source_uri == "<cpp-stdlib:list>"
    assert _create_stub_node(graph, "list", "python") == python
    assert _create_stub_node(graph, "list", "cpp") == cpp


@pytest.mark.parametrize("dialects", [("python", "cpp"), ("cpp", "python")])
def test_polyglot_resolution_does_not_reuse_another_language_stub(dialects):
    graph = Graph()
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::remove"))
    callers = {}
    for dialect in dialects:
        path = "app.py" if dialect == "python" else "app.cpp"
        callers[dialect] = graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{path}::run")
                                          .with_source(path, 1, 2))
        graph.add_edge(callers[dialect], placeholder, Edge.ambiguous(EdgeKind.CALLS))
    assert resolve_library_stubs(graph) == 2
    for dialect, caller in callers.items():
        target = next(iter(graph.out_neighbors(caller)))[0]
        assert graph.node(target).qualified_name == f"stub::{dialect}::list"
        assert graph.node(target).properties["dialect"] == dialect


@pytest.mark.parametrize("source_uri", ["app.rs", "app.ts", "app.cpp"])
def test_ambiguous_library_calls_without_receiver_remain_unresolved(source_uri):
    graph = Graph()
    caller = graph.add_node(Node.new(NodeKind.FUNCTION, "app::run").with_source(source_uri, 1, 2))
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::append"))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    assert resolve_library_stubs(graph) == 0
    assert next(iter(graph.out_neighbors(caller)))[0] == placeholder
