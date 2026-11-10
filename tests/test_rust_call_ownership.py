"""Rust calls retain project names and do not leak through lexical boundaries."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("name", ["print", "open", "get", "write", "_helper"])
def test_rust_project_calls_survive_name_filters(tmp_path, native, name, engine):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text(f"fn {name}() {{}} fn run() {{ {name}(); }}")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    targets = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "calls"}
    assert targets == {"call::" + name}
    target = graph.node(graph.find_by_qname("call::" + name))
    assert target.source_uri is None
    from graphician.extraction import call_resolution
    if engine == "native" and not HAS_RUST:
        pytest.skip("native extension unavailable")
    getattr(call_resolution, "_resolve_call_placeholders_" + engine)(graph)
    resolved = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
                if str(edge.kind) == "calls"}
    assert resolved == {"file::sample::" + name}


@pytest.mark.parametrize("native", [False, True])
def test_nested_rust_functions_own_their_calls(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text("fn run() { fn nested() { inner(); } let deferred = || later(); outer(); }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::run", "call::outer"),
                     ("file::sample::run::nested", "call::inner")}


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("name", ["_helper", "get", "with_capacity"])
def test_rust_macro_call_candidates_keep_names(tmp_path, native, name):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text(f"fn run() {{ assert!({name}()); }}")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
             if str(edge.kind) == "calls"}
    assert calls == {"call::" + name}
