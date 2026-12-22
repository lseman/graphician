"""C++ lambda bodies are deferred while capture initializers are evaluated."""

import pytest

from graphician.core import Graph


@pytest.mark.parametrize("native", [True])
@pytest.mark.parametrize("declaration,extra", [
    ("auto task = [] { deferred(); };", set()),
    ("auto task = [value = prepare()] { deferred(); };", {"call::prepare"}),
    ("struct Local { void work() { deferred(); } };", set()),
])
def test_cpp_deferred_bodies_and_capture_initializers(tmp_path, native, declaration, extra):
    if native:
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician._extract.extractors import extract_cpp_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("void run() { " + declaration + " immediate(); }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    caller = graph.find_by_qname("file::sample::run")
    targets = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(caller)
               if str(edge.kind) == "calls"}
    assert targets == {"call::immediate"} | extra
