"""Rust trait and foreign signatures remain visible without inventing bodies."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_rust_required_method_and_foreign_signature(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text('trait Save { fn save(&self); fn defaulted(&self) {} }\n'
                    'unsafe extern "C" { fn foreign(value: i32); }')
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    required = graph.node(graph.find_by_qname("file::sample::Save::save"))
    foreign = graph.node(graph.find_by_qname("file::sample::foreign"))
    assert str(required.kind) == "method"
    assert required.properties["is_declaration"] is True
    assert required.properties["is_abstract"] is True
    assert required.source_text == "fn save(&self);"
    assert str(foreign.kind) == "function"
    assert foreign.properties["is_declaration"] is True
    assert not foreign.properties.get("is_abstract", False)
    assert foreign.source_text == "fn foreign(value: i32);"
    defaulted = graph.node(graph.find_by_qname("file::sample::Save::defaulted"))
    assert not defaulted.properties.get("is_declaration", False)
    assert not any(str(edge.kind) == "calls" for _, _, _, edge in graph.edges())
