"""Unresolved bare-call nodes must not bridge unrelated callers in context."""

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _minimal_context


def make_graph():
    graph = Graph()
    ids = {name: graph.add_node(Node.new(NodeKind.FUNCTION, name))
           for name in ("start", "unrelated", "resolved", "related", "call::save")}
    graph.add_edge(ids["start"], ids["call::save"], Edge.ambiguous(EdgeKind.CALLS))
    graph.add_edge(ids["unrelated"], ids["call::save"], Edge.ambiguous(EdgeKind.CALLS))
    graph.add_edge(ids["start"], ids["resolved"], Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(ids["related"], ids["resolved"], Edge.extracted(EdgeKind.CALLS))
    return graph


def test_unresolved_call_is_visible_but_not_a_context_bridge():
    result = _minimal_context(make_graph(), {"target": "start", "max_hops": 2})
    nodes = {node["qualified_name"]: node for node in result["nodes"]}
    assert set(nodes) == {"start", "resolved", "related", "call::save"}
    assert nodes["call::save"]["traversal_boundary"] == "unresolved_call"
    assert all(edge["source"] != "unrelated" for edge in result["edges"])


def test_explicit_placeholder_target_can_inspect_potential_callers():
    result = _minimal_context(make_graph(), {"target": "call::save", "max_hops": 1})
    assert {node["qualified_name"] for node in result["nodes"]} == {"call::save", "start", "unrelated"}


@pytest.mark.parametrize("edge_kind", [EdgeKind.INHERITS, EdgeKind.IMPLEMENTS])
def test_unresolved_base_does_not_bridge_unrelated_types(edge_kind):
    graph = Graph()
    ids = {name: graph.add_node(Node.new(NodeKind.CLASS, name)) for name in
           ("file::a::Owner", "file::b::Unrelated", "file::shared::Parent",
            "file::c::Related", "type::Base")}
    for child in ("file::a::Owner", "file::b::Unrelated"):
        graph.add_edge(ids[child], ids["type::Base"], Edge.extracted(edge_kind))
    for child in ("file::a::Owner", "file::c::Related"):
        graph.add_edge(ids[child], ids["file::shared::Parent"], Edge.extracted(edge_kind))
    result = _minimal_context(graph, {"target": "file::a::Owner", "max_hops": 2})
    nodes = {node["qualified_name"]: node for node in result["nodes"]}
    assert set(nodes) == {"file::a::Owner", "file::shared::Parent", "file::c::Related", "type::Base"}
    assert nodes["type::Base"]["traversal_boundary"] == "unresolved_type"
    direct = _minimal_context(graph, {"target": "type::Base", "max_hops": 1})
    assert {node["qualified_name"] for node in direct["nodes"]} == {
        "type::Base", "file::a::Owner", "file::b::Unrelated",
    }


@pytest.mark.parametrize("name, properties", [
    ("stub::list", {}), ("external::list", {"is_stub": True}),
    ("external::import::list", {"_stub": True}),
])
def test_external_stub_is_visible_without_bridging_its_users(name, properties):
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::a.py::owner"))
    unrelated = graph.add_node(Node.new(NodeKind.FUNCTION, "file::b.py::unrelated"))
    stub = Node.new(NodeKind.CLASS, name).with_source("<python-stdlib:list>", 0, 0)
    for key, value in properties.items():
        stub = stub.with_property(key, value)
    external = graph.add_node(stub)
    graph.add_edge(owner, external, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(unrelated, external, Edge.extracted(EdgeKind.CALLS))
    result = _minimal_context(graph, {"target": "file::a.py::owner", "max_hops": 2})
    nodes = {node["qualified_name"]: node for node in result["nodes"]}
    assert set(nodes) == {"file::a.py::owner", name}
    assert nodes[name]["traversal_boundary"] == "external_stub"
    assert len(result["edges"]) == 1
    direct = _minimal_context(graph, {"target": name, "max_hops": 1})
    assert {node["qualified_name"] for node in direct["nodes"]} == {
        name, "file::a.py::owner", "file::b.py::unrelated",
    }


@pytest.mark.parametrize("mode,first", [
    ("review", "module"), ("debug", "caller"), ("implement", "callee"),
])
def test_mode_prioritizes_neighbors_under_limit(mode, first):
    graph = Graph()
    ids = {name: graph.add_node(Node.new(NodeKind.FUNCTION, name))
           for name in ("root", "module", "caller", "callee")}
    graph.add_edge(ids["root"], ids["module"], Edge.extracted(EdgeKind.IMPORTS))
    graph.add_edge(ids["root"], ids["callee"], Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(ids["caller"], ids["root"], Edge.extracted(EdgeKind.CALLS))
    result = _minimal_context(graph, {"target": "root", "mode": mode, "limit": 2})
    assert [node["name"] for node in result["nodes"]] == ["root", first]


def test_unknown_qualified_path_with_spaces_never_falls_back(monkeypatch):
    def unexpected_search(*args, **kwargs):
        pytest.fail("qualified names must resolve exactly")

    monkeypatch.setattr("graphician.interfaces.cli.response.search.context_seeds", unexpected_search)
    result = _minimal_context(make_graph(), {"target": "file::missing file.py::start"})
    assert "target not found" in result["error"]


def test_identifier_promotes_code_but_preserves_question_ranking(monkeypatch):
    graph = Graph()
    hits = []
    for kind, name in [(NodeKind.DIAGRAM, "widget.svg"), (NodeKind.CLASS, "WidgetFactory")]:
        graph.add_node(Node.new(kind, name).with_source(name, 1, 1))
        hits.append({"qualified_name": name, "name": name, "kind": kind.value})

    monkeypatch.setattr("graphician.analysis.search.hybrid_search",
                        lambda *args, **kwargs: {"results": hits})
    assert _minimal_context(graph, {"target": "widget"})["target"] == "WidgetFactory"
    assert _minimal_context(graph, {"target": "widget diagram"})["target"] == "widget.svg"


@pytest.mark.parametrize("path", [
    "examples/demo.py", "tests/unit/demo.py", r"src\__tests__\demo.ts",
    "src/widget.test.js", "src/widget.spec.ts", "pkg/widget_test.go", "test_widget.py",
])
def test_identifier_prefers_library_but_keeps_explicit_example(monkeypatch, path):
    graph = Graph()
    hits = []
    for source in (path, "src/contest/widget.py"):
        qname = f"file::{source}::Widget"
        graph.add_node(Node.new(NodeKind.CLASS, qname).with_source(source, 1, 1))
        hits.append({"qualified_name": qname, "name": "Widget", "kind": "class"})
    monkeypatch.setattr("graphician.analysis.search.hybrid_search",
                        lambda *args, **kwargs: {"results": hits})
    example, library = (hit["qualified_name"] for hit in hits)
    for query in ("Wid", "Widget"):
        result = _minimal_context(graph, {"target": query, "seed_limit": 1})
        assert result["target"] == library
        assert result["resolved_seeds"] == hits[1:]
    assert _minimal_context(graph, {"target": example})["target"] == example
    assert _minimal_context(graph, {"target": "Widget examples"})["target"] == example


def test_identifier_respects_exact_names_and_prefix_case(monkeypatch):
    graph = Graph()
    hits = []
    for path, name in [("examples/a.js", "send"), ("lib/b.js", "sendfile"), ("lib/c.js", "sendFile")]:
        qname = f"file::{path}::{name}"
        graph.add_node(Node.new(NodeKind.FUNCTION, qname).with_source(path, 1, 1))
        hits.append({"qualified_name": qname, "name": name, "kind": "function"})
    monkeypatch.setattr("graphician.analysis.search.hybrid_search",
                        lambda *args, **kwargs: {"results": hits})
    assert _minimal_context(graph, {"target": "SEND"})["target"] == hits[0]["qualified_name"]
    result = _minimal_context(graph, {"target": "sendF"})
    assert result["resolved_seeds"] == [hits[2], hits[0], hits[1]]


@pytest.mark.parametrize("query", ["Reader::read", "Reader.read", "outer::Reader::read"])
def test_owner_match_is_scoped_and_excludes_placeholders(query):
    graph = Graph()
    expected = "file::a.py::outer::Reader::read"
    for name in (expected, "file::b.py::OtherReader::read", "call::Reader::read",
                 "file::Reader::read", "file::c.py::Reader::read"):
        node = Node.new(NodeKind.METHOD, name)
        if name.startswith("file::c.py"):
            node = node.with_property("_stub", True)
        graph.add_node(node)
    result = _minimal_context(graph, {"target": query})
    assert result["target"] == expected
    assert result["resolution_method"] == "owner_match"


def test_owner_match_reports_ambiguous_definitions_and_accepts_exact_choice():
    graph = Graph()
    names = ["file::a.py::Reader::read", "file::a.py::Reader::read@42", "file::b.py::Reader::read"]
    for name in names:
        node = Node.new(NodeKind.METHOD, name)
        node.name = "read"
        graph.add_node(node)
    result = _minimal_context(graph, {"target": "Reader::read", "seed_limit": 2})
    assert "ambiguous" in result["error"]
    assert result["candidate_count"] == 3
    assert result["candidates"] == names[:2]
    assert _minimal_context(graph, {"target": names[1]})["target"] == names[1]
    assert "target not found" in _minimal_context(graph, {"target": "Missing::read"})["error"]


@pytest.mark.parametrize("relation, reason", [
    (EdgeKind.CALLS, "calls"), (EdgeKind.DEFINES, "defines"), (None, "same_scope"),
])
def test_context_symbol_uses_strongest_relationship(relation, reason):
    graph = Graph()
    anchor = "file::a.py::A::run"
    names = [anchor, "file::a.py::A::save", "file::a.py::B::save", "file::b.py::C::save"]
    ids = [graph.add_node(Node.new(NodeKind.METHOD, name)) for name in names]
    graph.add_edge(ids[0], ids[2], Edge.ambiguous(EdgeKind.CALLS))
    if relation:
        graph.add_edge(ids[0], ids[3], Edge.extracted(relation))
    result = _minimal_context(graph, {"target": "save", "context_symbol": anchor})
    assert result["target"] == names[3 if relation else 1]
    assert result["context_reason"] == reason
    assert result["resolution_method"] == "context_match"
    assert _minimal_context(graph, {"target": names[2], "context_symbol": anchor})["target"] == names[2]


def test_context_symbol_file_ties_and_unknown_anchor():
    graph = Graph()
    names = ["file::a.py::run", "file::a.py::A::save", "file::b.py::C::save"]
    for name in names:
        graph.add_node(Node.new(NodeKind.FUNCTION, name))
    params = {"target": "save", "context_symbol": "run"}
    result = _minimal_context(graph, params)
    assert result["context_reason"] == "same_file"
    assert result["target"] == names[1]
    graph.add_node(Node.new(NodeKind.METHOD, "file::a.py::B::save"))
    result = _minimal_context(graph, dict(params, seed_limit=1))
    assert result["candidate_count"] == 2
    assert result["candidates"] == [names[1]]
    for symbol in ("missing", "save"):
        assert "context_symbol" in _minimal_context(graph, dict(params, context_symbol=symbol))["error"]
