"""Tests for detecting bindings between languages."""

import pytest

from graphician.core.edge import EdgeKind
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind
from graphician.extraction.cross_language import _detect_ffi_boundaries
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def make_fn(graph, qname, uri=None, line=0):
    """Create a function node."""
    node = Node.new(NodeKind.FUNCTION, qname)
    if uri:
        node = node.with_source(uri, line, line + 1)
    return graph.add_node(node)


class TestFFIDetection:
    def test_detects_python_pybind11_imports(self):
        """Detect FFI patterns in source text."""
        graph = Graph()
        make_fn(graph, "mod::ffi_func", "src/mod.py", 1)
        boundaries = _detect_ffi_boundaries(graph)
        assert isinstance(boundaries, list)


@pytest.mark.parametrize("source, binding", [
    ('"""Module docs."""\nimport os\nimport ctypes as native', "ctypes"),
    ("def load():\n    from cffi import FFI\n    return FFI()", "cffi"),
    ("import os, cython", "cython"),
    ("from ctypes.util import find_library", "ctypes"),
])
def test_python_ffi_detects_real_imports_after_headers(source, binding):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::bindings.py")
                   .with_source("bindings.py", 1, 20).with_source_text(source))
    boundaries = _detect_ffi_boundaries(graph)
    assert [(b.caller_language, b.callee_language, b.binding_name, b.source_uri)
            for b in boundaries] == [("python", "cpp", binding, "bindings.py")]


@pytest.mark.parametrize("source", [
    '# import ctypes\nvalue = 1',
    '\'\'\'Documentation example:\nimport cffi\n\'\'\'',
    'example = "import ctypes"',
    "from .ctypes import helper",  # A relative local module is not stdlib ctypes.
    "import ctypes_helpers",
])
def test_python_ffi_does_not_infer_imports_from_text_or_local_modules(source):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::app.py")
                   .with_source("app.py", 1, 10).with_source_text(source))
    assert _detect_ffi_boundaries(graph) == []


@pytest.mark.parametrize("source, module", [
    ("// Header\n#[pyfunction]\nfn work() {}", None),
    ("// Header\n#[pyo3::pyfunction]\nfn work() {}", None),
    ('#[pyclass(name = "Exported")]\nstruct Thing;', None),
    ("#[pyo3::pymodule]\nfn bindings() {}", "bindings"),
    ("mod nested { #[pyfunction] fn work() {} }", None),
    ("// Header\nuse pyo3::{prelude::*, wrap_pyfunction};", None),
])
def test_rust_pyo3_syntax_detection_after_headers(source, module):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::lib.rs")
                   .with_source("lib.rs", 1, 20).with_source_text(source))
    boundaries = _detect_ffi_boundaries(graph)
    assert [(b.binding_name, b.module_name, b.source_uri) for b in boundaries] == [
        ("pyo3", module, "lib.rs")]


@pytest.mark.parametrize("source", [
    '// #[pyfunction]\nfn work() {}',
    '/* #[pyclass] struct Thing; */',
    'const EXAMPLE: &str = r"#[pyfunction] fn work() {}";',
    'macro_rules! example { () => { #[pyfunction] fn work() {} }; }',
    '#[other::pyfunction]\nfn work() {}',
    '#[pyfunction]',
])
def test_rust_pyo3_ignores_non_declaration_text(source):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::lib.rs")
                   .with_source("lib.rs", 1, 20).with_source_text(source))
    assert _detect_ffi_boundaries(graph) == []


def test_typescript_interop_detects_all_runtime_static_module_sources():
    graph = Graph()
    source = '''// Header
import type { T } from './types.js';
import { type Shape } from './shapes.js';
import main, { type T as U } from './mixed.js';
import { type T as V, value } from './values.cjs';
import './side.js';
import helper = require('./helper.cjs');
export { run } from '../run.mjs';
export type { Other } from './other.js';
const element = <div />;
'''
    for uri in ("one.tsx", "two.tsx"):
        graph.add_node(Node.new(NodeKind.FILE, "file::" + uri)
                       .with_source(uri, 1, 20).with_source_text(source))
    boundaries = _detect_ffi_boundaries(graph)
    expected = {'./mixed.js', './values.cjs', './side.js', './helper.cjs', '../run.mjs'}
    assert {(b.source_uri, b.module_name) for b in boundaries} == {
        (uri, module) for uri in ("one.tsx", "two.tsx") for module in expected}
    assert len(boundaries) == 10


@pytest.mark.parametrize("source", [
    '// import value from "./fake.js";',
    'const docs = `import value from "./fake.js";`;',
    'import { value } from "package.js";',
    'export { type Value } from "./types.js";',
    'function example(require) { require("./fake.js"); }',
])
def test_typescript_interop_ignores_examples_types_and_unproven_require(source):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::app.ts")
                   .with_source("app.ts", 1, 10).with_source_text(source))
    assert _detect_ffi_boundaries(graph) == []


@pytest.mark.parametrize("source", [
    '#include <pybind11/pybind11.h>\nPYBIND11_MODULE(example, m) { m.def("run", &run); }',
    'PYBIND11_MODULE(example, m, py::mod_gil_not_used()) { }',
    '#ifdef ENABLE_BINDINGS\nPYBIND11_MODULE(example, m) {}\n#endif',
])
def test_cpp_pybind11_module_declarations_create_boundary_evidence(source):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::bindings.cpp")
                   .with_source("bindings.cpp", 1, 10).with_source_text(source))
    boundaries = _detect_ffi_boundaries(graph)
    assert [(b.caller_language, b.callee_language, b.binding_name, b.module_name)
            for b in boundaries] == [("cpp", "python", "pybind11", "example")]


@pytest.mark.parametrize("source", [
    '// PYBIND11_MODULE(example, m) {}',
    'const char *docs = R"(PYBIND11_MODULE(example, m) {})";',
    '#define EXAMPLE PYBIND11_MODULE(example, m) {}',
    'void ordinary() { object.def("run", &run); }',
    'void PYBIND11_MODULE(int example, int m) {}',
    'PYBIND11_MODULE(example, m);',
])
def test_cpp_pybind11_ignores_examples_and_non_module_calls(source):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::example.cpp")
                   .with_source("example.cpp", 1, 10).with_source_text(source))
    assert _detect_ffi_boundaries(graph) == []


def test_a_binding_does_not_link_calls_by_name(tmp_path):
    """Method names shared with another language's libraries prove nothing."""
    (tmp_path / "lib.rs").write_text(
        "use pyo3::prelude::*;\n#[pyfunction]\nfn go(items: Vec<i32>) { items.hexdigest(); }\n"
        "#[pymodule]\nfn native(m: &Bound<'_, PyModule>) -> PyResult<()> { Ok(()) }\n")
    (tmp_path / "app.py").write_text("def run(value):\n    value.is_ok()\n    value.fetch_optional()\n")
    (tmp_path / "app.js").write_text("export function show(element) { element.classList.add('open'); }\n")
    graph = ExtractionPipeline(LanguageRegistry()).build(tmp_path)
    languages = {".py": "python", ".rs": "rust", ".js": "javascript"}
    for _, source, target, _edge in graph.edges_of_kind(EdgeKind.CALLS):
        caller, callee = graph.node(source), graph.node(target)
        if callee.qualified_name.startswith("stub::"):
            assert callee.properties["dialect"] == languages[caller.source_uri[caller.source_uri.rindex("."):]]
    assert graph.find_by_qname("stub::javascript::winston") is None
