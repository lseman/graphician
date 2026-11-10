"""Explicit Java constructors are definitions with their own call ownership."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_java_constructor_definition_and_calls(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    constructor = "Sample(int value) { initialize(value); }"
    path = tmp_path / "Sample.java"
    path.write_text("class Sample { " + constructor + " void work() { execute(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    node = graph.node(graph.find_by_qname("file::sample::Sample::Sample"))
    assert str(node.kind) == "method"
    assert node.properties["role"] == "constructor"
    assert node.source_text == constructor
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Sample::Sample", "call::initialize"),
                     ("file::sample::Sample::work", "call::execute")}
