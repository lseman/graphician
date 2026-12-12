"""Both C++ extraction backends follow the installed grammar's base clause."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("keyword", ["class", "struct"])
def test_cpp_multiple_qualified_and_template_bases(tmp_path, native, keyword):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    path = tmp_path / "a.cpp"
    path.write_text(f"{keyword} Child : public Base, virtual ns::Other<int> {{}};")
    graph = Graph()
    extract(path, graph, file_qn="file::a.cpp")
    bases = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
             if edge.kind is EdgeKind.INHERITS}
    assert bases == {"type::Base", "type::ns::Other<int>"}
    assert all(graph.node(graph.find_by_qname(base)).source_uri is None for base in bases)
