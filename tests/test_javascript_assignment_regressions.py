"""Assigned JavaScript APIs need distinct symbols, executable bodies and calls."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.analysis.search import hybrid_search
from graphician.core import EdgeKind, Graph
from graphician.extraction.languages.parsers.javascript import extract_file


@pytest.fixture(params=["python", "native"])
def extractor(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension is not installed")
        from graphician._extract.extractors import extract_javascript_file

        return extract_javascript_file
    return extract_file


@pytest.mark.parametrize("assignment,expected", [
    ("res.json = function json(value) { return serialize(value); };", ["res::json"]),
    ("exports.format = function inner(value) { return serialize(value); };", ["exports::format"]),
    ("Widget.prototype.format = async (value) => serialize(value);", ["Widget::prototype::format"]),
    ("api.first = api.second = function(value) { return serialize(value); };", ["api::first", "api::second"]),
    ("module.exports = function(value) { return serialize(value); };", ["module::exports"]),
    ("var legacy = function(value) { return serialize(value); };", ["legacy"]),
    ("const modern = (value) => serialize(value);", ["modern"]),
])
def test_assignments_preserve_public_identity_source_and_call_edges(tmp_path, extractor, assignment, expected):
    path = tmp_path / "api.js"
    source = "// Unicode prefix: café 日本語\n" + assignment + "\n"
    path.write_text(source)
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js", source_path=Path("api.js"))
    file_id = graph.find_by_qname("file::api.js")
    for name in expected:
        nid = graph.find_by_qname(f"file::api.js::{name}")
        assert nid is not None
        node = graph.node(nid)
        assert node.name == name.split("::")[-1]
        assert node.line_start == node.line_end == 2
        assert "serialize(value)" in node.source_text
        assert "Unicode prefix" not in node.source_text
        assert "café 日本語" in node.properties["leading_comments"]
        assert any(src == file_id and dst == nid and edge.kind == EdgeKind.DEFINES
                   for _, src, dst, edge in graph.edges())
        assert any(src == nid and graph.node(dst).qualified_name == "call::serialize"
                   and edge.kind == EdgeKind.CALLS for _, src, dst, edge in graph.edges())


def test_member_owners_prevent_same_name_collisions(tmp_path, extractor):
    path = tmp_path / "api.js"
    path.write_text("request.json = function() { return parse(); };\n"
                    "response.json = function() { return encode(); };\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js")
    first = graph.find_by_qname("file::api.js::request::json")
    second = graph.find_by_qname("file::api.js::response::json")
    assert first is not None and second is not None and first != second
    assert "parse()" in graph.node(first).source_text
    assert "encode()" in graph.node(second).source_text


def test_dynamic_assignment_targets_do_not_invent_static_symbols(tmp_path, extractor):
    path = tmp_path / "api.js"
    path.write_text("api[name] = function() { return dynamic(); };\n"
                    "factory().format = function() { return dynamic(); };\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js")
    names = {node.qualified_name for _, node in graph.nodes()}
    assert "file::api.js::api::name" not in names
    assert "file::api.js::format" not in names
    callbacks = [node for _, node in graph.nodes() if node.name.startswith("callback_")]
    assert len(callbacks) == 2
    assert all("dynamic()" in node.source_text for node in callbacks)


def call_names(graph, caller):
    nid = graph.find_by_qname(caller)
    assert nid is not None
    return {graph.node(dst).name for _, src, dst, edge in graph.edges()
            if src == nid and edge.kind == EdgeKind.CALLS}


def test_nested_functions_own_their_calls_without_parent_leakage(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function outer() {\n"
                    "  direct();\n"
                    "  function local() { nested(); }\n"
                    "  register(function named() { inside(); });\n"
                    "  const later = () => delayed();\n"
                    "  local();\n}\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    outer = "file::scopes.js::outer"
    assert call_names(graph, outer) == {"direct", "register", "local"}
    assert call_names(graph, outer + "::local") == {"nested"}
    assert call_names(graph, outer + "::later") == {"delayed"}
    named = [node for _, node in graph.nodes() if node.properties.get("declared_name") == "named"]
    assert len(named) == 1
    assert call_names(graph, named[0].qualified_name) == {"inside"}
    assert "callback_" in named[0].qualified_name


def test_same_line_callbacks_have_distinct_scopes(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("register(() => first(), () => second());\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    callbacks = [node for _, node in graph.nodes() if node.name.startswith("callback_")]
    assert len(callbacks) == 2
    assert len({node.qualified_name for node in callbacks}) == 2
    assert call_names(graph, "file::scopes.js") == {"register"}
    assert {tuple(call_names(graph, node.qualified_name)) for node in callbacks} == {
        ("first",), ("second",),
    }
    assert {node.source_text for node in callbacks} == {"() => first()", "() => second()"}


def test_sibling_function_and_class_scopes_do_not_merge(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function first() { function helper() { one(); } helper(); }\n"
                    "function second() { function helper() { two(); } helper(); }\n"
                    "class First { run() { one(); } }\n"
                    "class Second { run() { two(); } }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    assert call_names(graph, "file::scopes.js::first::helper") == {"one"}
    assert call_names(graph, "file::scopes.js::second::helper") == {"two"}
    assert call_names(graph, "file::scopes.js::First::run") == {"one"}
    assert call_names(graph, "file::scopes.js::Second::run") == {"two"}


def test_nested_function_inside_control_flow_keeps_lexical_owner(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function outer() { if (ready) { const later = () => delayed(); immediate(); } }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    assert call_names(graph, "file::scopes.js::outer") == {"immediate"}
    assert call_names(graph, "file::scopes.js::outer::later") == {"delayed"}


def test_only_immediately_invoked_callbacks_get_direct_call_edges(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function outer() { register(() => later()); (() => immediate())(); }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    outer = graph.find_by_qname("file::scopes.js::outer")
    callbacks = [node for _, node in graph.nodes() if node.name.startswith("callback_")]
    invoked = [node for node in callbacks if call_names(graph, node.qualified_name) == {"immediate"}]
    assert len(invoked) == 1
    targets = {graph.node(dst).qualified_name for _, src, dst, edge in graph.edges()
               if src == outer and edge.kind == EdgeKind.CALLS}
    assert targets == {"call::register", invoked[0].qualified_name}


def test_default_parameter_calls_belong_to_their_function(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function outer(value = fallback()) { function nested(value = hidden()) {} }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    assert call_names(graph, "file::scopes.js::outer") == {"fallback"}
    assert call_names(graph, "file::scopes.js::outer::nested") == {"hidden"}


def test_anonymous_class_methods_do_not_leak_into_outer_function(tmp_path, extractor):
    path = tmp_path / "scopes.js"
    path.write_text("function outer() { const Worker = class { run() { delayed(); } }; direct(); }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::scopes.js")
    assert call_names(graph, "file::scopes.js::outer") == {"direct"}
    methods = [node for _, node in graph.nodes() if node.name == "run"]
    assert len(methods) == 1
    assert "::outer::class_" in methods[0].qualified_name
    assert call_names(graph, methods[0].qualified_name) == {"delayed"}


def test_assigned_bodies_are_searchable_beyond_file_truncation(tmp_path, extractor):
    path = tmp_path / "api.js"
    path.write_text("// padding\n" * 1500 + "exports.rotate = function() {\n"
                    "  // rotate encryption keys before expiry\n  return encrypt();\n};\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js")
    result = hybrid_search(graph, "rotate encryption keys")["results"][0]
    assert result["qualified_name"] == "file::api.js::exports::rotate"


@pytest.mark.parametrize("prefix", [
    "/** Documentation belongs here. */\n",
    "// Documentation belongs here.\n",
])
def test_assigned_method_comments_supply_searchable_behavior(tmp_path, extractor, prefix):
    from graphician.analysis.search.content import content_search

    path = tmp_path / "api.js"
    path.write_text(prefix + "api.opaque = function() { return 1; };\napi.next = () => 2;\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js")
    wanted = graph.find_by_qname("file::api.js::api::opaque")
    assert content_search(graph, "documentation belongs")[0][0] == wanted
    other = graph.node(graph.find_by_qname("file::api.js::api::next"))
    assert not other.properties.get("leading_comments")


@pytest.mark.parametrize("prefix", [
    "// Distant documentation.\n\n",
    "previous(); // Trailing documentation.\n",
])
def test_assigned_methods_do_not_steal_unattached_comments(tmp_path, extractor, prefix):
    path = tmp_path / "api.js"
    path.write_text(prefix + "api.opaque = () => 1;\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js")
    node = graph.node(graph.find_by_qname("file::api.js::api::opaque"))
    assert not node.properties.get("leading_comments")


@pytest.mark.parametrize("expression,name", [
    ("this.set(value)", "set"),
    ("value.trim()", "trim"),
    ("value.concat([])", "concat"),
    ("_helper(value)", "_helper"),
    ("set(value)", "set"),
])
def test_call_extraction_does_not_apply_other_languages_name_filters(tmp_path, extractor, expression, name):
    path = tmp_path / "api.js"
    path.write_text("function run(value) { " + expression + "; }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js", source_path=Path("api.js"))
    caller = graph.find_by_qname("file::api.js::run")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
               if edge.kind is EdgeKind.CALLS}
    assert targets == {"call::" + name}


@pytest.mark.parametrize("engine", ["python", "native"])
def test_private_and_builtin_named_project_functions_remain_resolvable(tmp_path, extractor, engine):
    from graphician.extraction import call_resolution
    if engine == "native" and not HAS_RUST:
        pytest.skip("native extension unavailable")
    path = tmp_path / "api.js"
    path.write_text("function set(value) { return value; }\nfunction _helper(value) { return set(value); }\nfunction run(value) { return _helper(value); }\n")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js", source_path=Path("api.js"))
    resolver = (call_resolution._resolve_call_placeholders_python if engine == "python"
                else call_resolution._resolve_call_placeholders_native)
    resolver(graph)
    for caller_name, target_name in [("run", "_helper"), ("_helper", "set")]:
        caller = graph.find_by_qname("file::api.js::" + caller_name)
        targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
                   if edge.kind is EdgeKind.CALLS}
        assert targets == {"file::api.js::" + target_name}


@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("arrow", [False, True])
def test_assigned_arrow_does_not_bind_this_to_its_property_owner(tmp_path, extractor, engine, arrow):
    from graphician.extraction import call_resolution
    if engine == "native" and not HAS_RUST:
        pytest.skip("native extension unavailable")
    path = tmp_path / "api.js"
    value = "() => this.save()" if arrow else "function () { this.save(); }"
    path.write_text("const api = {}; api.save = function () {}; api.run = " + value + ";")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js", source_path=Path("api.js"))
    resolver = (call_resolution._resolve_call_placeholders_python if engine == "python"
                else call_resolution._resolve_call_placeholders_native)
    resolver(graph)
    caller = graph.find_by_qname("file::api.js::api::run")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
               if edge.kind is EdgeKind.CALLS}
    assert targets == ({"call::save"} if arrow else {"file::api.js::api::save"})


@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("arrow", [False, True])
def test_nested_arrow_inherits_method_this_while_regular_function_does_not(tmp_path, extractor, engine, arrow):
    from graphician.extraction import call_resolution
    if engine == "native" and not HAS_RUST:
        pytest.skip("native extension unavailable")
    value = "() => this.save()" if arrow else "function () { this.save(); }"
    path = tmp_path / "api.js"
    path.write_text("class Service { save() {} run() { const task = " + value + "; accept(task); } }\nclass Other { save() {} }")
    graph = Graph()
    extractor(path, graph, file_qn="file::api.js", source_path=Path("api.js"))
    resolver = (call_resolution._resolve_call_placeholders_python if engine == "python"
                else call_resolution._resolve_call_placeholders_native)
    resolver(graph)
    caller = graph.find_by_qname("file::api.js::Service::run::task")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
               if edge.kind is EdgeKind.CALLS}
    assert targets == ({"file::api.js::Service::save"} if arrow else {"call::save"})
