"""C++ definitions retain exact syntax spans and preserve CRLF."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("shape", ["plain", "crlf", "capped"])
def test_cpp_definition_source(tmp_path, native, shape):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    function = "void run() {\n helper();\n}"
    if shape == "capped":
        function = "void run() { /*" + "é" * 6000 + "*/ }"
    if shape == "crlf":
        function = function.replace("\n", "\r\n")
    structure = "struct Box { int value; }"
    path = tmp_path / "sample.cpp"
    path.write_bytes((function + " " + structure + ";").encode())
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    run = graph.node(graph.find_by_qname("file::sample::run"))
    box = graph.node(graph.find_by_qname("file::sample::Box"))
    assert run.source_text == function.encode()[:10_000].decode(errors="ignore")
    assert box.source_text == structure
