"""Java method contracts and native signatures are distinguished from bodies."""

import pytest

from graphician.core import Graph


@pytest.mark.parametrize("native", [True])
@pytest.mark.parametrize("source,declaration,abstract", [
    ("interface Api { void work(); }", True, True),
    ("abstract class Api { abstract void work(); }", True, True),
    ("class Api { native void work(); }", True, False),
    ("interface Api { default void work() {} }", False, False),
    ("class Api { void work() {} }", False, False),
])
def test_java_method_declaration_flags(tmp_path, native, source, declaration, abstract):
    if native:
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician._extract.extractors import extract_java_file as extract
    path = tmp_path / "Api.java"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    method = graph.node(graph.find_by_qname("file::sample::Api::work"))
    assert method.properties.get("is_declaration", False) is declaration
    assert method.properties.get("is_abstract", False) is abstract
    assert not any(str(edge.kind) == "calls" for _, _, _, edge in graph.edges())
