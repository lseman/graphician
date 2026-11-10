"""Turbofish and parentheses preserve Rust call target identity."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("expression,name,receiver", [
    ("convert::<u32>()", "convert", None),
    ("service.save::<u32>()", "save", "service"),
    ("Api::new::<u32>()", "new", "Api"),
    ("(convert::<u32>)()", "convert", None),
    ("((work))()", "work", None),
    ("crate::api::work()", "work", "crate::api"),
    ("crate::api::work::<u32>()", "work", "crate::api"),
])
def test_rust_generic_and_parenthesized_calls(tmp_path, native, expression, name, receiver):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text("fn run() { " + expression + "; }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = [(graph.node(src).qualified_name, graph.node(dst).qualified_name,
              edge.properties.get("call_receiver")) for _, src, dst, edge in graph.edges()
             if str(edge.kind) == "calls"]
    assert calls == [("file::sample::run", "call::" + name, receiver)]
