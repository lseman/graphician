"""C++ qualified and pointer/reference declarators retain the function name."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("definition,name", [
    ("void Api::run() { helper(); }", "Api::run"),
    ("int* produce() { helper(); return nullptr; }", "produce"),
    ("int& access() { helper(); return value; }", "access"),
])
def test_cpp_function_declarator_identity(tmp_path, native, definition, name):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("namespace api { " + definition + " }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    qname = "file::sample::api::" + name
    node_id = graph.find_by_qname(qname)
    assert node_id is not None
    assert graph.node(node_id).source_text == definition
    targets = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(node_id)
               if str(edge.kind) == "calls"}
    assert targets == {"call::helper"}
