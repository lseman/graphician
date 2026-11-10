"""Overload signatures must not hide executable definitions from search."""

from __future__ import annotations

import pytest

from graphician.analysis.search import hybrid_search
from graphician.analysis.search.content import content_search
from graphician.core import Graph, Node, NodeKind
from graphician.extraction.languages.parsers.python import extract_file
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("decorator", ["overload", "typing.overload", "typing_extensions.overload"])
@pytest.mark.parametrize("method", [False, True])
def test_implementation_replaces_overload_source_and_survives_persistence(tmp_path, decorator, method):
    source = f'''import typing
from typing import overload
import typing_extensions

@{decorator}
def process(value: int) -> int: ...
@{decorator}
def process(value: str) -> str: ...
def process(value):
    """Rotate encryption keys before expiry."""
    return rotate_keys(value)
'''
    if method:
        source = "class Worker:\n" + "\n".join("    " + line for line in source.splitlines())
    path = tmp_path / "app.py"
    path.write_text(source)
    graph = Graph()
    extract_file(path, graph, file_qn="file::app.py", source_path=path)
    qname = "file::app.py::" + ("Worker::" if method else "") + "process"
    nid = graph.find_by_qname(qname)
    node = graph.node(nid)
    assert node.properties["is_declaration"] is False
    assert "overload" not in node.properties.get("decorators", [])
    assert "return rotate_keys(value)" in node.source_text
    assert source.splitlines()[node.line_start - 1].strip() == "def process(value):"
    assert source.splitlines()[node.line_end - 1].strip() == "return rotate_keys(value)"
    assert any(target.name == "rotate_keys" for _, target in graph.nodes())
    assert hybrid_search(graph, "rotate encryption keys")["results"][0]["qualified_name"] == qname
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        restored = store.load_graph()
        assert restored.node(restored.find_by_qname(qname)).source_text == node.source_text


def test_overload_only_symbols_keep_declaration_locations(tmp_path):
    path = tmp_path / "api.pyi"
    path.write_text("from typing import overload\n@overload\ndef process(value: int) -> int: ...\n"
                    "@overload\ndef process(value: str) -> str: ...\n")
    graph = Graph()
    extract_file(path, graph, file_qn="file::api.pyi")
    node = graph.node(graph.find_by_qname("file::api.pyi::process"))
    assert node.properties["is_declaration"] is True
    assert node.line_start == 3


def test_declaration_upgrade_invalidates_content_cache_and_cannot_downgrade():
    graph = Graph()
    declaration = (Node.new(NodeKind.FUNCTION, "app::process").with_source("app.py", 1, 1)
                   .with_source_text("def process(value): ...")
                   .with_property("is_declaration", True))
    nid = graph.add_node(declaration)
    assert not content_search(graph, "rotate encryption")
    implementation = (Node.new(NodeKind.FUNCTION, "app::process").with_source("app.py", 4, 6)
                      .with_source_text("def process(value):\n    # rotate encryption keys\n    pass")
                      .with_property("is_declaration", False))
    assert graph.add_node(implementation) == nid
    assert content_search(graph, "rotate encryption")[0][0] == nid
    graph.add_node(Node.new(NodeKind.FUNCTION, "app::process").with_source("app.py", 8, 8)
                   .with_source_text("def process(value): ...")
                   .with_property("is_declaration", True))
    assert graph.node(nid).line_start == 4
    assert "rotate encryption" in graph.node(nid).source_text


def test_declaration_in_another_file_does_not_replace_source():
    graph = Graph()
    nid = graph.add_node(Node.new(NodeKind.FUNCTION, "app::process").with_source("api.pyi", 2, 2)
                         .with_property("is_declaration", True))
    graph.add_node(Node.new(NodeKind.FUNCTION, "app::process").with_source("other.py", 8, 10)
                   .with_property("is_declaration", False))
    assert graph.node(nid).source_uri == "api.pyi"
    assert graph.node(nid).line_start == 2
