"""Leading underscores are visibility conventions, not missing call evidence."""

from pathlib import Path

import pytest

from graphician._extract.python import extract_python_file as extract_file
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    resolve_call_placeholders,
)


@pytest.mark.parametrize("native", [True])
@pytest.mark.parametrize("name", ["_helper", "__helper", "__call__"])
def test_private_and_explicit_dunder_calls_preserve_receiver_identity(tmp_path, native, name):
    extract, resolve = extract_file, resolve_call_placeholders
    if native:
        from graphician._extract.python import extract_python_file
        extract, resolve = extract_python_file, _resolve_call_placeholders_native
    path = tmp_path / "main.py"
    path.write_text(f"class A:\n    def {name}(self, value): pass\n    def run(self, value):\n        return self.{name}(value)\n"
                    f"class B:\n    def {name}(self, value): pass\n")
    graph = Graph()
    extract(path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    owner = graph.find_by_qname("file::main.py::A::run")
    assert any(graph.node(dst).qualified_name == "call::" + name for dst, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.CALLS)
    resolve(graph)
    assert {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.CALLS} == {"file::main.py::A::" + name}


@pytest.mark.parametrize("native", [True])
def test_nested_private_calls_retain_both_direct_edges(tmp_path, native):
    extract, resolve = extract_file, resolve_call_placeholders
    if native:
        from graphician._extract.python import extract_python_file
        extract, resolve = extract_python_file, _resolve_call_placeholders_native
    path = tmp_path / "main.py"
    path.write_text("def _parse(value): return value\nclass Serializer:\n    def _scan(self, value): return value\n"
                    "    def loads(self, value): return self._scan(_parse(value))\n")
    graph = Graph()
    extract(path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    resolve(graph)
    owner = graph.find_by_qname("file::main.py::Serializer::loads")
    assert {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.CALLS} == {"file::main.py::Serializer::_scan", "file::main.py::_parse"}
