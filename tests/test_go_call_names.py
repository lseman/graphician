"""Extraction preserves calls whose names may belong to project declarations."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("name", ["print", "len", "open", "get", "write", "parse", "_helper", "Work"])
def test_go_project_call_names_survive_extraction(tmp_path, native, name, engine):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract

    path = tmp_path / "sample.go"
    path.write_text(f"package sample\nfunc {name}() {{}}\nfunc Run() {{ {name}() }}\n")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = [(graph.node(src), graph.node(dst)) for _, src, dst, edge in graph.edges()
             if str(edge.kind) == "calls"]
    assert len(calls) == 1
    caller, target = calls[0]
    assert caller.qualified_name == "file::sample::Run"
    assert target.qualified_name == f"call::{name}"
    assert target.source_uri is None

    from graphician.extraction import call_resolution
    if engine == "native" and not HAS_RUST:
        pytest.skip("native extension unavailable")
    resolver = (call_resolution._resolve_call_placeholders_python if engine == "python"
                else call_resolution._resolve_call_placeholders_native)
    resolver(graph)
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Run", f"file::sample::{name}")}


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("expression,target", [
    ("(Work)()", "Work"), ("(((Work)))()", "Work"),
    ("(service.Work)()", "Work"), ("(handlers[index])()", None),
])
def test_parenthesized_go_calls(tmp_path, native, expression, target):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    path = tmp_path / "sample.go"
    path.write_text("package sample\nfunc Run() { " + expression + " }\n")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    targets = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "calls"}
    assert targets == ({"call::" + target} if target else set())


@pytest.mark.parametrize("native", [False, True])
def test_deep_go_syntax_does_not_depend_on_python_recursion_limit(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    depth = 1500
    path = tmp_path / "sample.go"
    path.write_text("package sample\nfunc Run() { " + "(" * depth + "Work" + ")" * depth + "() }\n")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    targets = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "calls"}
    assert targets == {"call::Work"}
    assert graph.node(graph.find_by_qname("file::sample")).properties["parse_has_errors"] is False
