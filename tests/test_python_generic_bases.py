"""Static generic bases keep their qualified identity across extraction backends."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph, NodeKind
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
)
from graphician.extraction.languages.parsers.python import extract_file
from graphician.extraction.type_resolution import resolve_type_placeholders


@pytest.fixture(params=["python", "native"])
def backend(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.python import extract_python_file
        return extract_python_file, _resolve_call_placeholders_native
    return extract_file, _resolve_call_placeholders_python


def extract(tmp_path, backend, source):
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    return graph


@pytest.mark.parametrize("base,expected", [("Base[T]", "Base"), ("pkg.Base[str]", "pkg.Base"),
                                            ("Outer[T].Inner[U]", "Outer.Inner"), ("(pkg.Base[T])", "pkg.Base")])
def test_generic_base_references_preserve_qualifiers(tmp_path, backend, base, expected):
    graph = extract(tmp_path, backend, f"class Child({base}): pass\n")
    owner = graph.find_by_qname("file::main.py::Child")
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.INHERITS} == {"type::" + expected}


def test_generic_inheritance_resolves_methods_and_type_edges(tmp_path, backend):
    graph = extract(tmp_path, backend, "class Base:\n    def save(self): pass\nclass Child(Base[str]):\n"
                                       "    def run(self): self.save()\n")
    backend[1](graph)
    resolve_type_placeholders(graph)
    caller = graph.find_by_qname("file::main.py::Child::run")
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
            if edge.kind is EdgeKind.CALLS} == {"file::main.py::Base::save"}
    child = graph.find_by_qname("file::main.py::Child")
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(child)
            if edge.kind is EdgeKind.INHERITS} == {"file::main.py::Base"}


@pytest.mark.parametrize("base,kind", [("Protocol[T]", NodeKind.TRAIT), ("typing.Protocol[T]", NodeKind.TRAIT),
                                       ("typing.TypedDict[T]", NodeKind.TYPE), ("MyTypedDictionary[T]", NodeKind.CLASS)])
def test_generic_protocol_and_typeddict_classification(tmp_path, backend, base, kind):
    graph = extract(tmp_path, backend, f"class Child({base}): pass\n")
    node = graph.node(graph.find_by_qname("file::main.py::Child"))
    assert node.kind is kind


@pytest.mark.parametrize("base", ["factory()", "factory().Base[T]"])
def test_dynamic_base_expressions_do_not_invent_static_inheritance(tmp_path, backend, base):
    graph = extract(tmp_path, backend, f"class Child({base}): pass\n")
    owner = graph.find_by_qname("file::main.py::Child")
    assert not any(edge.kind is EdgeKind.INHERITS for _, edge in graph.out_neighbors(owner))


def test_subscript_lookup_does_not_bind_to_an_unrelated_class(tmp_path, backend):
    graph = extract(tmp_path, backend, "registry = {}\nclass Base: pass\nclass Child(registry['Base'][T]): pass\n")
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.py::Child")
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.INHERITS} == {"type::registry"}
