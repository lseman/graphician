"""Go definitions retain their exact syntax span independently of source lines."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("crlf", [False, True])
def test_go_definition_source(tmp_path, native, crlf):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    expected = {
        "Box": "Box struct {\n Value int\n}",
        "Alias": "Alias = Box",
        "Run": "func Run() {\n Work()\n}",
        "Save": "func (b Box) Save() {}",
        "First": "First, Second = 1, 2",
        "Second": "First, Second = 1, 2",
        "Limit": "Limit = 3",
    }
    source = ('package sample\ntype ' + expected["Box"] + '; type Alias = Box\n'
              + expected["Run"] + '; ' + expected["Save"] + '\n'
              + 'var (\n First, Second = 1, 2\n)\nconst Limit = 3\nvar _ = 4\n')
    if crlf:
        source = source.replace("\n", "\r\n")
        expected = {name: text.replace("\n", "\r\n") for name, text in expected.items()}
    path = tmp_path / "sample.go"
    path.write_bytes(source.encode())
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    actual = {node.name: node.source_text for _, node in graph.nodes()
              if node.source_uri == str(path) and str(node.kind) != "file"}
    assert actual == expected


@pytest.mark.parametrize("native", [False, True])
def test_go_function_source_cap_preserves_utf8(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    declaration = "func Run() { /*" + "é" * 6000 + "*/ }"
    path = tmp_path / "sample.go"
    path.write_text("package sample\n" + declaration)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    node = graph.node(graph.find_by_qname("file::sample::Run"))
    assert node.source_text == declaration.encode()[:10_000].decode(errors="ignore")
    assert node.line_start == node.line_end == 2
