"""Java native snippets retain exact declaration spans and original line endings."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("crlf", [False, True])
def test_java_exact_definition_source(tmp_path, native, crlf):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    method = "void work() {\n helper();\n}"
    declaration = "class Sample { " + method + " void neighbor() {} }"
    if crlf:
        method = method.replace("\n", "\r\n")
        declaration = declaration.replace("\n", "\r\n")
    path = tmp_path / "Sample.java"
    path.write_bytes(declaration.encode())
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    owner = graph.node(graph.find_by_qname("file::sample::Sample"))
    work = graph.node(graph.find_by_qname("file::sample::Sample::work"))
    assert owner.source_text == declaration
    assert work.source_text == method
