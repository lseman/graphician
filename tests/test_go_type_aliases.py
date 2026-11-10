"""Go aliases remain type aliases even when their target is an inline struct."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("target", ["struct { Value int }", "interface { Save() }", "int", "Box[int]"])
def test_go_alias_kind_and_role(tmp_path, native, target):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    path = tmp_path / "sample.go"
    path.write_text("package sample\ntype Box[T any] struct {}\n"
                    + f"type Alias = {target}\ntype Named struct {{ Value int }}\n")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    alias = graph.node(graph.find_by_qname("file::sample::Alias"))
    assert str(alias.kind) == "type"
    assert alias.properties.get("role") == "type_alias"
    assert alias.source_text == "Alias = " + target
    named = graph.node(graph.find_by_qname("file::sample::Named"))
    assert str(named.kind) == "class"
    assert "role" not in named.properties
