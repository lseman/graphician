"""Macros are searchable definitions in a namespace separate from functions."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph
from graphician.extraction import call_resolution


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("has_function", [False, True])
def test_rust_macro_namespace_and_resolution(tmp_path, native, engine, has_function):
    if (native or engine == "native") and not HAS_RUST:
        pytest.skip("native extension unavailable")
    if native:
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    definition = "macro_rules! work { () => { 1 }; }"
    path = tmp_path / "sample.rs"
    path.write_text(definition + (" fn work() {}" if has_function else "")
                    + " fn run() { work(); }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    macro = graph.node(graph.find_by_qname("file::sample::macro::work"))
    assert macro.properties["role"] == "macro"
    assert macro.source_text == definition
    getattr(call_resolution, "_resolve_call_placeholders_" + engine)(graph)
    calls = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
             if str(edge.kind) == "calls"}
    assert calls == ({"file::sample::work"} if has_function else {"call::work"})
