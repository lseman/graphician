"""Shared call extraction uses the graph's stable NodeId values."""

import pytest
import tree_sitter as ts
import tree_sitter_python

from graphician.core import EdgeKind, Graph, Node, NodeKind
from graphician.extraction.languages.parsers.base import _emit_calls


@pytest.mark.parametrize("legacy_int", [False, True])
def test_shared_call_extraction_accepts_typed_and_legacy_caller_ids(legacy_int):
    source = b"def run(): outer(inner())\n"
    tree = ts.Parser(ts.Language(tree_sitter_python.language())).parse(source)
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::main.py::run"))
    _emit_calls(tree.root_node.named_children[0], source, graph, owner.value if legacy_int else owner)
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.CALLS} == {"call::outer", "call::inner"}
