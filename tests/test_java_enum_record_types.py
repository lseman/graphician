"""Java enum and record declarations retain kind, scope and implemented types."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("declaration,role", [
    ("enum Choice implements Save { FIRST, SECOND }", "enum"),
    ("record Choice(int value) implements Save {}", "record"),
])
def test_java_enum_and_record_type_definitions(tmp_path, native, declaration, role):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    path = tmp_path / "Owner.java"
    path.write_text("interface Owner { " + declaration + " }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    qname = "file::sample::Owner::Choice"
    node = graph.node(graph.find_by_qname(qname))
    assert str(node.kind) == "class"
    assert node.properties["role"] == role
    assert node.source_text == declaration
    edges = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "implements"}
    assert edges == {(qname, "type::Save")}
