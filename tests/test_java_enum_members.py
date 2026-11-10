"""Enum declaration wrappers must not hide Java members from either backend."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_java_enum_methods_constructors_and_nested_types(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    constructor = "Choice() { initialize(); }"
    method = "void run() { work(); }"
    path = tmp_path / "Choice.java"
    path.write_text("enum Choice { FIRST; " + constructor + " " + method
                    + " static class Nested {} }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for name, source in [("Choice", constructor), ("run", method)]:
        member = graph.node(graph.find_by_qname("file::sample::Choice::" + name))
        assert member is not None
        assert str(member.kind) == "method"
        assert member.source_text == source
    assert graph.find_by_qname("file::sample::Choice::Nested") is not None
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Choice::Choice", "call::initialize"),
                     ("file::sample::Choice::run", "call::work")}
