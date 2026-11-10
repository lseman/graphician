"""Rust definition snippets use exact syntax spans, not whole-line approximations."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("crlf", [False, True])
def test_rust_exact_definition_source(tmp_path, native, crlf):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    definitions = {"run": "fn run() {\n work();\n}", "Box": "struct Box { value: i32 }",
                   "Choice": "enum Choice { One }", "Save": "trait Save { fn save(&self); }"}
    source = " ".join(definitions.values())
    if crlf:
        source = source.replace("\n", "\r\n")
        definitions = {name: text.replace("\n", "\r\n") for name, text in definitions.items()}
    path = tmp_path / "sample.rs"
    path.write_bytes(source.encode())
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for name, expected in definitions.items():
        node = graph.node(graph.find_by_qname("file::sample::" + name))
        assert node.source_text == expected
