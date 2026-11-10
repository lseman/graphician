"""Unnamed namespaces retain definitions and calls in file-local scope."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_cpp_anonymous_namespace_contents(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("namespace api { namespace { void work() { hidden(); } } "
                    "void work() { visible(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::api::__anon::work", "call::hidden"),
                     ("file::sample::api::work", "call::visible")}
