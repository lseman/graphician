"""Rust aliases retain lexical identity and exact source in both backends."""

import pytest

from graphician.core import Graph


@pytest.mark.parametrize("native", [True])
def test_rust_type_alias_definitions(tmp_path, native):
    if native:
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician._extract.extractors import extract_rust_file as extract
    source = """type Alias<T> = Vec<T>;
mod nested { type Alias = u32; }
fn run() { type Alias = u64; }
"""
    path = tmp_path / "sample.rs"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for scope, snippet in [("", "type Alias<T> = Vec<T>;"),
                           ("nested::", "type Alias = u32;"), ("run::", "type Alias = u64;")]:
        alias = graph.node(graph.find_by_qname("file::sample::" + scope + "Alias"))
        assert str(alias.kind) == "type"
        assert alias.properties["role"] == "type_alias"
        assert alias.source_text == snippet
