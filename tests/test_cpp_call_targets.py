"""C++ call extraction retains project names and explicit receivers."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("expression,name,receiver", [
    ("convert<int>()", "convert", None),
    ("service.save<int>()", "save", "service"),
    ("api::nested::convert<int>()", "convert", "api::nested"),
    ("((work))()", "work", None),
    ("(convert<int>)()", "convert", None),
    ("_helper()", "_helper", None), ("get()", "get", None),
    ("service.save()", "save", "service"), ("pointer->save()", "save", "pointer"),
    ("api::nested::work()", "work", "api::nested"),
])
def test_cpp_call_target_and_receiver(tmp_path, native, expression, name, receiver):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("void run() { " + expression + "; }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = [(graph.node(src).qualified_name, graph.node(dst).qualified_name,
              edge.properties.get("call_receiver"), graph.node(dst).source_uri)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"]
    assert calls == [("file::sample::run", "call::" + name, receiver, None)]
