"""Rust const/static values are searchable, scoped, non-function definitions."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_rust_constants_and_statics(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    source = """const VALUE: u32 = 1;
static STORAGE: u32 = 2;
mod nested { const VALUE: u32 = 3; }
fn run() { const VALUE: u32 = 4; }
const _: u32 = 0;
"""
    path = tmp_path / "sample.rs"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for scope, snippet, role in [("VALUE", "const VALUE: u32 = 1;", "constant"),
                                  ("STORAGE", "static STORAGE: u32 = 2;", "static"),
                                  ("nested::VALUE", "const VALUE: u32 = 3;", "constant"),
                                  ("run::VALUE", "const VALUE: u32 = 4;", "constant")]:
        node = graph.node(graph.find_by_qname("file::sample::" + scope))
        assert str(node.kind) == "variable"
        assert node.properties["role"] == role
        assert node.source_text == snippet
    assert graph.find_by_qname("file::sample::_") is None
