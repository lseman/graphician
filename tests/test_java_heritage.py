"""Java heritage clauses retain base names without keywords/type arguments."""

import pytest

from graphician.core import Graph


@pytest.mark.parametrize("native", [True])
def test_java_class_and_interface_heritage(tmp_path, native):
    if native:
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician._extract.extractors import extract_java_file as extract
    path = tmp_path / "Child.java"
    path.write_text("class Child extends api.Base<String> implements Save, api.Load<Integer> {}\n"
                    "interface Both extends Save, api.Load<String> {}")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    edges = {(graph.node(src).qualified_name, graph.node(dst).qualified_name, str(edge.kind))
             for _, src, dst, edge in graph.edges() if str(edge.kind) in {"inherits", "implements"}}
    assert edges == {
        ("file::sample::Child", "type::api.Base", "inherits"),
        ("file::sample::Child", "type::Save", "implements"),
        ("file::sample::Child", "type::api.Load", "implements"),
        ("file::sample::Both", "type::Save", "inherits"),
        ("file::sample::Both", "type::api.Load", "inherits"),
    }
    assert all(src != dst for _, src, dst, edge in graph.edges())
    for name in ("api.Base", "Save", "api.Load"):
        assert graph.node(graph.find_by_qname("type::" + name)).source_uri is None
