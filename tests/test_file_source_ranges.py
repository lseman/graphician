"""File source spans cover complete input, independently of snippet caps."""

import importlib
from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.fixture(params=["python", "javascript", "typescript", "cpp", "go", "java", "rust"])
def language(request):
    return request.param


@pytest.fixture(params=[False, True])
def extract(request, language):
    if request.param:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        module = importlib.import_module("graphician._extract.python" if language == "python"
                                         else "graphician._extract.extractors")
        return getattr(module, "extract_" + language + "_file")
    module = importlib.import_module("graphician.extraction.languages.parsers." + language)
    return module.extract_file


@pytest.mark.parametrize("shape", ["empty", "single", "multiline", "trailing", "crlf", "capped"])
def test_file_range_and_source_cover_entire_input(tmp_path, language, extract, shape):
    comment = "#" if language == "python" else "//"
    source = {"empty": "", "single": comment + " one", "multiline": comment + " one\n" + comment + " two",
              "trailing": comment + " one\n" + comment + " two\n",
              "crlf": comment + " one\r\n" + comment + " two\r\n",
              "capped": comment + "é" * 6000 + "\n" + comment + " tail\n"}[shape]
    suffix = {"python": ".py", "javascript": ".js", "typescript": ".ts", "cpp": ".cpp",
              "go": ".go", "java": ".java", "rust": ".rs"}[language]
    path = tmp_path / ("input" + suffix)
    path.write_bytes(source.encode())
    graph = Graph()
    extract(path, graph, file_qn="file::input", source_path=Path(path.name))
    node = graph.node(graph.find_by_qname("file::input"))
    assert node.line_start == 1
    assert node.line_end == source.count("\n") + 1
    assert node.source_text == source.encode()[:10_000].decode(errors="ignore")


def test_native_go_declaration_query(tmp_path):
    """Exercise real grammar nodes, including aliases and local declarations."""
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    from graphician._extract.extractors import extract_go_file

    path = tmp_path / "sample.go"
    path.write_text(
        "package sample\n"
        "type Box struct { Value int }\n"
        "type Alias = Box\n"
        "var Global = 1\n"
        "const Limit = 2\n"
        "func Run() { var local = 1; _ = local }\n"
        "func (b *Box) Save() {}\n"
    )
    graph = Graph()
    extract_go_file(path, graph, file_qn="file::sample")
    declarations = {node.name: str(node.kind) for _, node in graph.nodes()}
    assert declarations == {
        "sample": "file", "Box": "class", "Alias": "type",
        "Global": "variable", "Limit": "variable", "Run": "function", "Save": "method",
    }
