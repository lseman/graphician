"""Tests for cross-language call resolution (Tier 8)."""

import pytest

from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind
from graphician.extraction.cross_language import (
    CrossLanguageRegistry,
    FFIBoundary,
    _detect_ffi_boundaries,
    _infer_stub_dialect,
    build_cross_language_registry,
    enrich_with_cross_language_data,
    resolve_cross_language_calls,
)


def make_fn(graph, qname, uri=None, line=0):
    """Create a function node."""
    node = Node.new(NodeKind.FUNCTION, qname)
    if uri:
        node = node.with_source(uri, line, line + 1)
    return graph.add_node(node)


def make_stub(graph, qname, dialect):
    """Create a stub class node."""
    node = Node.new(NodeKind.CLASS, qname)
    node = node.with_source(f"<{dialect}-stdlib:{qname}>", 0, 0)
    node = node.with_property("dialect", dialect)
    node = node.with_property("is_stub", True)
    return graph.add_node(node)


class TestFFIDetection:
    def test_detects_python_pybind11_imports(self):
        """Detect FFI patterns in source text."""
        graph = Graph()
        make_fn(graph, "mod::ffi_func", "src/mod.py", 1)
        boundaries = _detect_ffi_boundaries(graph)
        assert isinstance(boundaries, list)


class TestCrossLanguageResolution:
    def test_cross_language_resolves_rust_stub_from_python(self):
        """Python calling a Rust stub function via PyO3 should resolve."""
        graph = Graph()
        caller = make_fn(graph, "src/main.py::run_app", "src/main.py", 10)
        call_node = Node.new(NodeKind.FUNCTION, "call::process_request")
        call_id = graph.add_node(call_node)
        graph.add_edge(caller, call_id, Edge.ambiguous(EdgeKind.CALLS))

        registry = CrossLanguageRegistry()
        registry.add_boundary(FFIBoundary("rust", "python", "pyo3", "src/lib.rs"))
        registry.register_type("stub::Vec", "rust", NodeKind.CLASS, "rust", exportable=True)
        registry.register_type("stub::String", "rust", NodeKind.CLASS, "rust", exportable=True)
        registry._callee_index["process_request"] = ["stub::Vec"]

        make_stub(graph, "stub::Vec", "rust")
        make_stub(graph, "stub::String", "rust")

        resolved = resolve_cross_language_calls(graph, registry)
        assert resolved >= 1

    def test_cross_language_creates_stub_when_missing(self):
        """Should create stub nodes for unresolved cross-language targets."""
        graph = Graph()
        caller = make_fn(graph, "src/app.py::main", "src/app.py", 1)
        call_node = Node.new(NodeKind.FUNCTION, "call::create_user")
        call_id = graph.add_node(call_node)
        graph.add_edge(caller, call_id, Edge.ambiguous(EdgeKind.CALLS))

        registry = CrossLanguageRegistry()
        registry.add_boundary(FFIBoundary("rust", "python", "pyo3", "src/lib.rs"))
        registry.register_type("stub::JSONParser", "rust", NodeKind.CLASS, "rust")
        registry._callee_index["create_user"] = ["stub::JSONParser"]

        resolved = resolve_cross_language_calls(graph, registry)
        assert resolved >= 1

        stub = graph.find_by_qname("stub::JSONParser")
        assert stub is not None
        assert graph.node(stub).properties["dialect"] == "rust"
        assert graph.node(stub).source_uri == "<rust-stdlib:JSONParser>"

    def test_cross_language_noop_for_unrelated_calls(self):
        """Calls to unknown methods should not be resolved."""
        graph = Graph()
        caller = make_fn(graph, "src/main.py::foo", "src/main.py", 1)
        call_node = Node.new(NodeKind.FUNCTION, "call::unknown_method_xyz")
        call_id = graph.add_node(call_node)
        graph.add_edge(caller, call_id, Edge.ambiguous(EdgeKind.CALLS))

        registry = CrossLanguageRegistry()
        registry._callee_index["bar"] = ["stub::SomeType"]

        resolved = resolve_cross_language_calls(graph, registry)
        assert resolved == 0


class TestEnrichCrossLanguage:
    def test_enrichment_returns_stats(self):
        """enrich_with_cross_language_data returns proper statistics."""
        graph = Graph()
        make_fn(graph, "src/main.py::run", "src/main.py", 1)

        stats = enrich_with_cross_language_data(graph)
        assert isinstance(stats, dict)
        assert "boundaries_detected" in stats
        assert "registry_types" in stats
        assert "resolved" in stats
        assert "unresolved_remaining" in stats


class TestStubDialectInference:
    def test_infer_rust_dialect(self):
        assert _infer_stub_dialect("Vec") == "rust"
        assert _infer_stub_dialect("HashMap") == "rust"
        assert _infer_stub_dialect("Result") == "rust"

    def test_infer_cpp_dialect(self):
        assert _infer_stub_dialect("vector") == "cpp"
        assert _infer_stub_dialect("shared_ptr") == "cpp"

    def test_infer_javascript_dialect(self):
        assert _infer_stub_dialect("Promise") == "javascript"
        assert _infer_stub_dialect("Buffer") == "javascript"

    def test_default_python(self):
        assert _infer_stub_dialect("MyCustomType") == "python"
        assert _infer_stub_dialect("List") == "python"


def test_cross_language_removes_exact_placeholders_and_preserves_other_calls():
    graph = Graph()
    caller = make_fn(graph, "file::main.py::run", "main.py")
    registry = CrossLanguageRegistry()
    registry.add_boundary(FFIBoundary("rust", "python", "pyo3", "src/lib.rs"))
    registry.register_type("stub::JSONParser", "rust", NodeKind.CLASS, "rust")
    stub = make_stub(graph, "stub::JSONParser", "rust")
    for name in ["create_user", "parse_user"]:
        registry._callee_index[name] = ["stub::JSONParser"]
        placeholder = make_fn(graph, "call::" + name)
        graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    real = make_fn(graph, "file::local.py::existing", "local.py")
    graph.add_edge(caller, real, Edge.extracted(EdgeKind.CALLS))
    assert resolve_cross_language_calls(graph, registry) == 1
    assert list(graph.out_neighbors(caller)) == [
        (real, Edge.extracted(EdgeKind.CALLS)),
        (stub, Edge.inferred(EdgeKind.CALLS, 0.5)
         .with_property("resolved_from", "call_placeholder::cross_language")
         .with_property("cross_language", True)),
    ]
    assert graph.find_by_qname("call::create_user") is None
    assert graph.find_by_qname("call::parse_user") is None
    assert resolve_cross_language_calls(graph, registry) == 0


def test_cross_language_requires_a_boundary_and_a_unique_exported_target():
    graph = Graph()
    caller = make_fn(graph, "file::app.py::run", "app.py")
    placeholder = make_fn(graph, "call::push")
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    registry = CrossLanguageRegistry()
    registry.register_type("stub::Vec", "rust", NodeKind.CLASS, "rust")
    registry._callee_index["push"] = ["stub::Vec"]
    assert resolve_cross_language_calls(graph, registry) == 0
    assert graph.find_by_qname("stub::Vec") is None
    assert next(iter(graph.out_neighbors(caller)))[0] == placeholder

    # An unrelated language boundary does not authorize Rust resolution.
    registry.add_boundary(FFIBoundary("cpp", "python", "ctypes", "ffi.py"))
    assert resolve_cross_language_calls(graph, registry) == 0
    registry.add_boundary(FFIBoundary("rust", "python", "pyo3", "lib.rs"))
    registry.register_type("stub::Other", "rust", NodeKind.CLASS, "rust")
    registry._callee_index["push"].append("stub::Other")
    assert resolve_cross_language_calls(graph, registry) == 0
    assert graph.find_by_qname("call::push") == placeholder

    registry._types["stub::Other"].exportable = False
    assert resolve_cross_language_calls(graph, registry) == 1
    assert graph.find_by_qname("call::push") is None


def test_registry_preserves_language_identity_when_bindings_are_present():
    boundaries = [FFIBoundary("rust", "python", "pyo3", "lib.rs"),
                  FFIBoundary("python", "rust", "pyo3", "app.py")]
    registry = build_cross_language_registry(Graph(), boundaries)
    for dialect, name in [("rust", "Path"), ("python", "Path"),
                          ("rust", "String"), ("javascript", "String"),
                          ("python", "list"), ("cpp", "list")]:
        target = registry._types[f"stub::{dialect}::{name}"]
        assert target.language == target.source_dialect == dialect
    for candidates in registry._callee_index.values():
        assert len(candidates) == len(set(candidates))


def test_builtin_registry_resolves_to_a_language_qualified_stub():
    graph = Graph()
    caller = make_fn(graph, "file::app.py::check", "app.py")
    placeholder = make_fn(graph, "call::is_ok")
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    registry = build_cross_language_registry(
        graph, [FFIBoundary("rust", "python", "pyo3", "lib.rs")])
    assert resolve_cross_language_calls(graph, registry) == 1
    target = graph.find_by_qname("stub::rust::Result")
    assert target is not None
    assert graph.node(target).source_uri == "<rust-stdlib:Result>"
    assert graph.node(target).properties["dialect"] == "rust"
    assert next(iter(graph.out_neighbors(caller)))[0] == target
    assert graph.find_by_qname("call::is_ok") is None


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


def test_registry_lookup_filters_names_and_registration_is_idempotent():
    registry = CrossLanguageRegistry()
    for name in ("stub::rust::Path", "stub::python::Path", "stub::rust::Vec"):
        dialect = name.split("::")[1]
        registry.register_type(name, dialect, NodeKind.CLASS, dialect)
    registry.register_type("stub::rust::Vec", "rust", NodeKind.CLASS, "rust")
    assert [target.qualified_name for target in registry.lookup_by_name("Vec")] == ["stub::rust::Vec"]
    assert {target.qualified_name for target in registry.lookup_by_name("Path")} == {
        "stub::rust::Path", "stub::python::Path"}
    assert [target.qualified_name for target in registry.lookup_by_name("stub::rust::Path")] == [
        "stub::rust::Path"]
    assert registry.lookup_by_name("missing") == []
    registry._callee_index["push"] = ["stub::rust::Vec", "stub::rust::Vec", "stale::missing"]
    assert [target.qualified_name for target in registry.lookup_by_name("push")] == ["stub::rust::Vec"]
    assert registry._callee_index["Vec"] == ["stub::rust::Vec"]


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
