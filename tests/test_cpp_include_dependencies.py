"""C++ include dependencies are retained independently of namespace definitions."""

import pytest

from graphician.core import Graph


@pytest.mark.parametrize("native", [True])
def test_cpp_literal_includes_and_namespaces(tmp_path, native):
    if native:
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician._extract.extractors import extract_cpp_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text('''#include <vector>
#if FEATURE
#include "local.hpp"
#else
#include <string>
#endif
#include COMPUTED_HEADER
namespace detail { void run() {} }
''')
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    targets = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "imports"}
    assert targets == {"include::vector", "include::local.hpp", "include::string"}
    for qname in targets:
        assert graph.node(graph.find_by_qname(qname)).source_uri is None
