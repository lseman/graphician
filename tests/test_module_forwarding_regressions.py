"""Public Python imports resolve through packages without guessing at cycles."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
)
from graphician.extraction.languages.parsers.python import extract_file


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("consumer", ["from pkg import fetch as load\ndef run(): load()\n",
                                      "import pkg\ndef run(): pkg.fetch()\n"])
def test_package_reexports_follow_aliases(tmp_path, native, consumer):
    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    graph = Graph()
    sources = {
        "main.py": consumer,
        "pkg/__init__.py": "from .bridge import fetch\n",
        "pkg/bridge.py": "from .api import get as fetch\n",
        "pkg/api.py": "def get(): pass\n",
        "other.py": "def fetch(): pass\n",
    }
    for relative, text in sources.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + relative, source_path=Path(relative))
    resolver = _resolve_call_placeholders_native if native else _resolve_call_placeholders_python
    resolver(graph)
    caller = graph.find_by_qname("file::main.py::run")
    target = graph.find_by_qname("file::pkg/api.py::get")
    assert any(source == caller and destination == target and edge.kind is EdgeKind.CALLS
               for _, source, destination, edge in graph.edges())


@pytest.mark.parametrize("native", [False, True])
def test_package_import_cycle_does_not_guess(tmp_path, native):
    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    graph = Graph()
    for relative, text in {
        "main.py": "from pkg import fetch\ndef run(): fetch()\n",
        "pkg/__init__.py": "from .bridge import fetch\n",
        "pkg/bridge.py": "from . import fetch\n",
        "other.py": "def fetch(): pass\n",
    }.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + relative, source_path=Path(relative))
    resolver = _resolve_call_placeholders_native if native else _resolve_call_placeholders_python
    assert resolver(graph) == 0


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("override", [False, True])
def test_imported_class_keeps_identity_through_inheritance(tmp_path, native, override):
    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    graph = Graph()
    sources = {
        "main.py": "from pkg import Store as S\ndef run(): S.save()\n",
        "pkg/__init__.py": "from .storage import Store\n",
        "pkg/storage.py": "from .base import Base\nclass Store(Base):\n" + ("    def save(): pass\n" if override else "    pass\n"),
        "pkg/base.py": "class Base:\n    def save(): pass\n",
        "other.py": "class Store:\n    def save(): pass\nclass Base:\n    def save(): pass\n",
    }
    for relative, text in sources.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + relative, source_path=Path(relative))
    resolver = _resolve_call_placeholders_native if native else _resolve_call_placeholders_python
    resolver(graph)
    caller = graph.find_by_qname("file::main.py::run")
    expected = "file::pkg/storage.py::Store::save" if override else "file::pkg/base.py::Base::save"
    targets = {graph.node(destination).qualified_name for _, source, destination, edge in graph.edges()
               if source == caller and edge.kind is EdgeKind.CALLS}
    assert targets == {expected}


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("statement,receiver,package", [
    ("import pkg.tools", "pkg.tools.Base", ""),
    ("import pkg.tools as tools", "tools.Base", ""),
    ("from pkg import tools as api", "api.Base", ""),
    ("import pkg", "pkg.tools.Base", "from . import tools\n"),
    ("from pkg.tools import Outer as O", "O.Inner", ""),
])
def test_qualified_python_module_and_nested_class_bindings(tmp_path, native, statement, receiver, package):
    from graphician.extraction.type_resolution import resolve_type_placeholders

    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    graph = Graph()
    sources = {
        "main.py": statement + f"\nclass Child({receiver}): pass\ndef run(): {receiver}.save()\n",
        "pkg/__init__.py": package,
        "pkg/tools.py": "class Base:\n    def save(): pass\nclass Outer:\n    class Inner:\n        def save(): pass\n",
        "other.py": "class Base:\n    def save(): pass\n",
    }
    for relative, text in sources.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + relative, source_path=Path(relative))
    resolver = _resolve_call_placeholders_native if native else _resolve_call_placeholders_python
    resolver(graph)
    resolve_type_placeholders(graph)
    expected_class = "file::pkg/tools.py::" + ("Outer::Inner" if receiver == "O.Inner" else "Base")
    caller = graph.find_by_qname("file::main.py::run")
    targets = {graph.node(destination).qualified_name for _, source, destination, edge in graph.edges()
               if source == caller and edge.kind is EdgeKind.CALLS}
    assert targets == {expected_class + "::save"}
    child = graph.find_by_qname("file::main.py::Child")
    assert {graph.node(destination).qualified_name for destination, edge in graph.out_neighbors(child)
            if edge.kind is EdgeKind.INHERITS} == {expected_class}


@pytest.mark.parametrize("native", [False, True])
def test_explicit_package_export_wins_over_same_named_submodule(tmp_path, native):
    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    graph = Graph()
    sources = {
        "main.py": "import pkg\ndef run(): pkg.tools.Base.save()\n",
        "pkg/__init__.py": "from .alt import Tools as tools\n",
        "pkg/alt.py": "class Tools:\n    class Base:\n        def save(): pass\n",
        "pkg/tools.py": "class Base:\n    def save(): pass\n",
    }
    for relative, text in sources.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + relative, source_path=Path(relative))
    resolver = _resolve_call_placeholders_native if native else _resolve_call_placeholders_python
    resolver(graph)
    caller = graph.find_by_qname("file::main.py::run")
    assert {graph.node(destination).qualified_name for _, source, destination, edge in graph.edges()
            if source == caller and edge.kind is EdgeKind.CALLS} == {"file::pkg/alt.py::Tools::Base::save"}
