"""Default trait bodies are methods; nested functions keep function identity."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_rust_trait_default_method_kind(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text("trait Save { fn save(&self) { fn inner() { work(); } inner(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    method = graph.node(graph.find_by_qname("file::sample::Save::save"))
    inner = graph.node(graph.find_by_qname("file::sample::Save::save::inner"))
    assert str(method.kind) == "method"
    assert str(inner.kind) == "function"
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Save::save", "call::inner"),
                     ("file::sample::Save::save::inner", "call::work")}
