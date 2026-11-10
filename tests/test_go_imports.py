"""Go imports retain dependency edges for all import syntaxes."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_go_import_dependencies(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract

    path = tmp_path / "main.go"
    path.write_text('''package main
import "fmt"
import (
    alias "example.org/library"
    _ "example.org/driver"
    . "example.org/dot"
    `example.org/raw`
)
''')
    graph = Graph()
    extract(path, graph, file_qn="file::main")
    modules = {node.qualified_name: node for _, node in graph.nodes()
               if str(node.kind) == "module"}
    expected = {"module::" + path for path in (
        "fmt", "example.org/library", "example.org/driver", "example.org/dot", "example.org/raw",
    )}
    assert set(modules) == expected
    assert all(node.source_uri is None for node in modules.values())
    file_id = graph.find_by_qname("file::main")
    edges = list(graph.edges())
    assert len(edges) == 5
    assert all(str(edge.kind) == "imports" for _, _, _, edge in edges)
    assert {graph.node(dst).qualified_name for _, src, dst, _ in edges if src == file_id} == expected
