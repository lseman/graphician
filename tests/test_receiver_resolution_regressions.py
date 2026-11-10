"""Receiver evidence constrains both resolution backends before weak heuristics."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
    common_prefix_len,
)
from graphician.extraction.languages.parsers.python import extract_file


@pytest.fixture(params=["python", "native"])
def resolve(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension is unavailable")
        # Call the native adapter directly: a silent fallback must not pass parity tests.
        return _resolve_call_placeholders_native
    return _resolve_call_placeholders_python


def add(graph, name, path, kind=NodeKind.FUNCTION, source=""):
    return graph.add_node(Node.new(kind, name).with_source(path, 1, 3).with_source_text(source))


def call(graph, receiver, name="persist", path="src/main.py", source=""):
    caller = add(graph, f"file::{path}::run", path, source=source)
    target = graph.add_node(Node.new(NodeKind.FUNCTION, f"call::{name}"))
    edge = Edge.ambiguous(EdgeKind.CALLS).with_property("call_receiver", receiver)
    graph.add_edge(caller, target, edge)
    return caller, target


@pytest.mark.parametrize("receiver,name,path", [
    ("Object", "create", "examples/create.js"),
    ("external", "persist", "src/main.py"),
    ("JSON", "parse", "src/parser.js"),
])
def test_qualified_calls_do_not_bind_to_unique_unrelated_free_functions(resolve, receiver, name, path):
    graph = Graph()
    caller, placeholder = call(graph, receiver, name)
    add(graph, f"file::{path}::{name}", path)
    assert resolve(graph) == 0
    assert [(nid, edge.confidence) for nid, edge in graph.out_neighbors(caller)] == [
        (placeholder, Confidence.AMBIGUOUS),
    ]


def test_receiver_type_beats_same_file_and_unique_name_shortcuts(resolve):
    graph = Graph()
    caller, _ = call(graph, "store", source="def run(store: Store):\n    store.persist()")
    add(graph, "file::src/main.py::Other::persist", "src/main.py", NodeKind.METHOD)
    wanted = add(graph, "file::types.py::Store::persist", "types.py", NodeKind.METHOD)
    assert resolve(graph) == 1
    assert [(nid, edge.confidence) for nid, edge in graph.out_neighbors(caller)] == [
        (wanted, Confidence.INFERRED),
    ]


def test_known_receiver_type_rejects_only_mismatched_candidate(resolve):
    graph = Graph()
    caller, placeholder = call(graph, "store", source="def run(store: Store):\n    store.persist()")
    add(graph, "file::types.py::Other::persist", "types.py", NodeKind.METHOD)
    assert resolve(graph) == 0
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [placeholder]


def test_popularity_cannot_override_missing_receiver_support(resolve):
    graph = Graph()
    caller, placeholder = call(graph, "unknown_object")
    popular = add(graph, "file::one.py::Other::persist", "one.py", NodeKind.METHOD)
    add(graph, "file::two.py::Another::persist", "two.py", NodeKind.METHOD)
    for index in range(10):
        source = add(graph, f"file::client{index}.py::run", f"client{index}.py")
        graph.add_edge(source, popular, Edge.extracted(EdgeKind.CALLS))
    assert resolve(graph) == 0
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [placeholder]


def test_static_javascript_member_owner_is_positive_evidence(resolve):
    graph = Graph()
    caller, _ = call(graph, "res", "json", path="response.js")
    wanted = add(graph, "file::response.js::res::json", "response.js", NodeKind.METHOD)
    add(graph, "file::response.js::req::json", "response.js", NodeKind.METHOD)
    assert resolve(graph) == 1
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [wanted]


def test_this_uses_enclosing_class_instead_of_same_file_method(resolve):
    graph = Graph()
    caller = add(graph, "file::main.js::Store::run", "main.js", NodeKind.METHOD)
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::persist"))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS)
                   .with_property("call_receiver", "this"))
    wanted = add(graph, "file::main.js::Store::persist", "main.js", NodeKind.METHOD)
    add(graph, "file::main.js::Other::persist", "main.js", NodeKind.METHOD)
    assert resolve(graph) == 1
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [wanted]


@pytest.mark.parametrize("override", [False, True])
def test_inherited_methods_resolve_and_overrides_take_precedence(resolve, override):
    graph = Graph()
    caller, _ = call(graph, "store", source="def run(store: Store):\n    store.persist()")
    derived = add(graph, "file::types.py::Store", "types.py", NodeKind.CLASS)
    base = add(graph, "file::types.py::Base", "types.py", NodeKind.CLASS)
    graph.add_edge(derived, base, Edge.extracted(EdgeKind.INHERITS))
    wanted = add(graph, "file::types.py::Base::persist", "types.py", NodeKind.METHOD)
    if override:
        wanted = add(graph, "file::types.py::Store::persist", "types.py", NodeKind.METHOD)
    assert resolve(graph) == 1
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [wanted]


@pytest.mark.parametrize("statement,receiver,owner", [
    ("import pkg.tools as tools", "tools", ""),
    ("import pkg.tools", "pkg.tools", ""),
    ("from pkg import tools as util", "util", ""),
    ("from . import tools as util", "util", ""),
    ("from pkg.tools import Store as S", "S", "Store::"),
])
def test_module_and_class_aliases_provide_exact_receiver_evidence(tmp_path, resolve, statement, receiver, owner):
    source = tmp_path / "main.py"
    source.write_text(statement + f"\ndef run():\n    {receiver}.persist()\n")
    graph = Graph()
    extract_file(source, graph, file_qn="file::pkg/main.py", source_path=Path("pkg/main.py"))
    caller = graph.find_by_qname("file::pkg/main.py::run")
    wanted = add(graph, f"file::pkg/tools.py::{owner}persist", "pkg/tools.py", NodeKind.METHOD if owner else NodeKind.FUNCTION)
    add(graph, "file::pkg/tools/other.py::persist", "pkg/tools/other.py")
    assert resolve(graph) == 1
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [wanted]


def test_common_prefix_stops_at_first_divergence():
    assert common_prefix_len("a::x::shared", "a::y::shared") == 1


def test_frequency_margin_compares_against_strongest_runner_up(resolve):
    graph = Graph()
    caller = add(graph, "file::app/main.py::run", "app/main.py")
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, "call::shared"))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    # The weak runner-up appears first, but the strongest one determines
    # whether the winner meets the required 2x popularity margin.
    for index, count in enumerate([1, 10, 9]):
        target = add(graph, f"file::vendor{index}/api.py::shared", f"vendor{index}/api.py")
        for seed in range(count):
            source = add(graph, f"file::seed{index}_{seed}.py::run", f"seed{index}_{seed}.py")
            graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    assert resolve(graph) == 0
    assert [nid for nid, _ in graph.out_neighbors(caller)] == [placeholder]
