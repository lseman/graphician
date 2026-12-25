"""Python calls into PyO3 modules link to the Rust code they run."""
from __future__ import annotations

from pathlib import Path

import pytest

from graphician.analysis.reach_from_tests import distances_from_tests
from graphician.core import EdgeKind, Graph
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline

LIB = '''
use pyo3::prelude::*;
mod shapes;

fn inner() -> i32 { 1 }

#[pyfunction]
#[pyo3(signature = (name="x"))]
fn compute(name: &str) -> i32 { inner() }

#[pyfunction(name = "renamed")]
fn original() -> i32 { 2 }

#[pyfunction]
fn unregistered() -> i32 { 3 }

#[pymodule]
#[pyo3(name = "_core")]
fn module(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(compute, m)?)?;
    m.add_function(wrap_pyfunction!(original, m)?)?;
    m.add_class::<shapes::PyShape>()?;
    Ok(())
}
'''
SHAPES = '''
use pyo3::prelude::*;

#[cfg_attr(feature = "python", pyclass(name = "Shape"))]
pub struct PyShape { size: i32 }

#[pymethods]
impl PyShape {
    #[new]
    fn build(size: i32) -> Self { PyShape { size } }
    fn area(&self) -> i32 { self.size }
    #[pyo3(name = "grow")]
    fn py_grow(&mut self) {}
}

impl PyShape {
    fn hidden(&self) {}
}
'''


def _build(root: Path, files: dict[str, str]) -> Graph:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return ExtractionPipeline(LanguageRegistry()).build(root)


def _native_calls(graph: Graph) -> set[tuple[str, str]]:
    """List (caller, Rust callee) names for calls leaving Python."""
    found = set()
    for _, source, target, _edge in graph.edges_of_kind(EdgeKind.CALLS):
        caller, callee = graph.node(source), graph.node(target)
        assert caller is not None and callee is not None
        if (caller.source_uri or "").endswith(".py") and (callee.source_uri or "").endswith(".rs"):
            found.add((caller.name, callee.name))
    return found


CRATE = {"native/src/lib.rs": LIB, "native/src/shapes.rs": SHAPES, "pkg/__init__.py": ""}


def test_imported_functions_classes_and_methods_link_to_rust(tmp_path: Path) -> None:
    graph = _build(tmp_path, {**CRATE, "pkg/use.py": (
        "from . import _core\n"
        "from ._core import Shape, compute as run, renamed\n\n"
        "def functions():\n    run()\n    renamed()\n\n"
        "def attribute():\n    _core.compute()\n\n"
        "def methods():\n    shape = Shape(1)\n    shape.area()\n    shape.grow()\n"
    )})
    assert _native_calls(graph) == {
        ("functions", "compute"), ("functions", "original"), ("attribute", "compute"),
        ("methods", "build"), ("methods", "area"), ("methods", "py_grow"),
    }


def test_only_exposed_names_link(tmp_path: Path) -> None:
    graph = _build(tmp_path, {**CRATE, "pkg/use.py": (
        "from ._core import Shape, original, unregistered\n"
        "from other import compute\n\n"
        "def wrong_names():\n    original()\n    unregistered()\n    Shape(1).hidden()\n\n"
        "def wrong_module():\n    compute()\n\n"
        "def no_import(shape):\n    shape.area()\n    inner()\n"
    )})
    assert _native_calls(graph) == {("wrong_names", "build")}


@pytest.mark.parametrize("loader", [
    "from importlib import import_module\n_mod = import_module('._core', __name__)\n",
    "import importlib\n_mod = importlib.import_module('pkg._core')\n",
])
def test_reexports_through_a_dynamic_import(tmp_path: Path, loader: str) -> None:
    graph = _build(tmp_path, {**CRATE,
        "pkg/__init__.py": loader + "compute = _mod.compute\nShape = _mod.Shape\n",
        "app.py": "from pkg import Shape, compute\n\ndef run():\n    compute()\n    Shape(1).area()\n"})
    assert _native_calls(graph) == {("run", "compute"), ("run", "build"), ("run", "area")}


def test_type_stubs_lead_to_the_code_they_describe(tmp_path: Path) -> None:
    graph = _build(tmp_path, {**CRATE,
        "pkg/_core.pyi": ("class Shape:\n    def __init__(self, size: int) -> None: ...\n"
                          "    def area(self) -> int: ...\n"
                          "def compute(name: str = ...) -> int: ...\n"
                          "def make() -> Shape: ...\n"),
        "app.py": ("from pkg._core import compute, make\n\n"
                   "def run():\n    compute()\n    make().area()\n")})
    assert _native_calls(graph) == {("run", "compute"), ("run", "area")}


def test_declarative_modules(tmp_path: Path) -> None:
    graph = _build(tmp_path, {
        "src/lib.rs": ("#[pyo3::pymodule]\nmod fast {\n    use pyo3::prelude::*;\n\n"
                       "    #[pyfunction]\n    fn go() -> i32 { 1 }\n}\n"),
        "app.py": "import fast\n\ndef run():\n    fast.go()\n"})
    assert _native_calls(graph) == {("run", "go")}


def test_a_module_name_shared_by_two_crates_is_not_guessed(tmp_path: Path) -> None:
    graph = _build(tmp_path, {
        "one/src/lib.rs": LIB, "two/src/lib.rs": LIB, "one/src/shapes.rs": SHAPES,
        "app.py": "from _core import compute\n\ndef run():\n    compute()\n"})
    assert _native_calls(graph) == set()


def test_python_tests_reach_rust_code(tmp_path: Path) -> None:
    graph = _build(tmp_path, {**CRATE,
        "tests/test_core.py": "from pkg._core import compute\n\ndef test_compute():\n    assert compute() == 1\n"})
    distances = distances_from_tests(graph)
    reached = {graph.node_by_value(index).name: distance for index, distance in distances.items()}
    assert reached == {"compute": 1, "inner": 2}
