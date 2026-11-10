"""Incremental graphs must retain the relationships a clean build finds."""

from __future__ import annotations

import hashlib
from collections import Counter

import pytest

from graphician.core import NodeKind
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def pipeline():
    return ExtractionPipeline(LanguageRegistry(), workers=1)


def structure(graph):
    nodes = {(node.qualified_name, node.kind.value, node.source_uri) for _, node in graph.nodes()}
    edges = Counter((graph.node(src).qualified_name, graph.node(dst).qualified_name, edge.kind.value)
                    for _, src, dst, edge in graph.edges())
    return nodes, edges


@pytest.mark.parametrize("change", ["edit", "delete", "rename"])
def test_incremental_matches_clean_build_for_dependent_callers(tmp_path, change):
    callee = tmp_path / "a.py"
    callee.write_text("def helper():\n    return 1\n")
    (tmp_path / "b.py").write_text("from a import helper\ndef run():\n    return helper()\n")
    (tmp_path / "c.py").write_text("from b import run\ndef entry():\n    return run()\n")
    (tmp_path / "test_app.py").write_text("from c import entry\ndef test_entry():\n    assert entry()\n")
    # A filename sharing a prefix must not be removed by replacement.
    (tmp_path / "a.py.py").write_text("def unrelated():\n    return 3\n")
    initial = pipeline().build(tmp_path)
    if change == "delete":
        callee.unlink()
        changed, deleted = [], ["a.py"]
    else:
        callee.write_text("def helper():\n    return 2\n" if change == "edit"
                          else "def replacement():\n    return 2\n")
        changed, deleted = ["a.py"], []
    incremental = pipeline().update(tmp_path, initial, changed, deleted)
    clean = pipeline().build(tmp_path)
    assert structure(incremental) == structure(clean)
    assert incremental.find_by_qname("file::a.py.py::unrelated") is not None


def test_update_reuses_hashes_and_skips_unrelated_file_extraction(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("def helper():\n    return 1\n")
    (tmp_path / "b.py").write_text("def unrelated():\n    return 5\n")
    initial = pipeline().build(tmp_path)
    unrelated = initial.find_by_qname("file::b.py::unrelated")
    (tmp_path / "a.py").write_text("def helper():\n    return 2\n")
    hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
              for path in tmp_path.glob("*.py")}
    updater = pipeline()
    monkeypatch.setattr(updater, "discover_files", lambda _: pytest.fail("duplicate scan"))
    processed = []
    extract = updater._process_file

    def record(path, root):
        processed.append(path.name)
        extract(path, root)

    monkeypatch.setattr(updater, "_process_file", record)
    graph = updater.update(tmp_path, initial, ["a.py"], [], file_hashes=hashes)
    assert processed == ["a.py"]
    assert graph.find_by_qname("file::b.py::unrelated") == unrelated
    assert updater._file_hashes == hashes
    assert updater.update(tmp_path, graph, [], []) is graph


def test_reused_pipeline_full_rebuild_discards_old_symbols(tmp_path):
    source = tmp_path / "app.py"
    source.write_text("def old():\n    return 1\n")
    extractor = pipeline()
    extractor.build(tmp_path)
    source.write_text("def new():\n    return 2\n")
    graph = extractor.build(tmp_path)
    assert graph.find_by_qname("file::app.py::old") is None
    assert any(node.kind == NodeKind.FUNCTION and node.name == "new" for _, node in graph.nodes())


@pytest.mark.parametrize("language", ["python", "javascript"])
def test_incremental_reexport_retarget_matches_clean_build(tmp_path, language):
    if language == "javascript":
        sources = {
            "a.js": "export function save() {}",
            "b.js": "export function save() {}",
            "index.js": "export {save} from './a.js';",
            "main.js": "import {save} from './index.js'; function run() { save(); }",
        }
        barrel, replacement = "index.js", "export {save} from './b.js';"
    else:
        (tmp_path / "pkg").mkdir()
        sources = {
            "pkg/a.py": "def save(): pass\n",
            "pkg/b.py": "def save(): pass\n",
            "pkg/__init__.py": "from .a import save\n",
            "main.py": "from pkg import save\ndef run(): save()\n",
        }
        barrel, replacement = "pkg/__init__.py", "from .b import save\n"
    for name, text in sources.items():
        (tmp_path / name).write_text(text)
    initial = pipeline().build(tmp_path)
    (tmp_path / barrel).write_text(replacement)
    incremental = pipeline().update(tmp_path, initial, [barrel], [])
    clean = pipeline().build(tmp_path)
    assert structure(incremental) == structure(clean)


@pytest.mark.parametrize("extension", ["py", "js"])
def test_new_module_invalidates_previously_unresolved_import(tmp_path, extension):
    main = tmp_path / f"main.{extension}"
    main.write_text("from added import save\ndef run(): save()\n" if extension == "py"
                    else "import {save} from './added.js'; function run() { save(); }")
    initial = pipeline().build(tmp_path)
    added = tmp_path / f"added.{extension}"
    added.write_text("def save(): pass\n" if extension == "py" else "export function save() {}")
    incremental = pipeline().update(tmp_path, initial, [added.name], [])
    assert structure(incremental) == structure(pipeline().build(tmp_path))


def test_added_qualified_python_module_uses_loaded_import_path(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/__init__.py").write_text("")
    (tmp_path / "main.py").write_text("import pkg.tools\ndef run(): pkg.tools.save()\n")
    initial = pipeline().build(tmp_path)
    (tmp_path / "pkg/tools.py").write_text("def save(): pass\n")
    incremental = pipeline().update(tmp_path, initial, ["pkg/tools.py"], [])
    assert structure(incremental) == structure(pipeline().build(tmp_path))


def test_deleted_forwarder_invalidates_transitive_consumers(tmp_path):
    sources = {
        "storage.js": "export function save() {}",
        "bridge.js": "export {save} from './storage.js';",
        "index.js": "export {save} from './bridge.js';",
        "main.js": "import {save} from './index.js'; function run() { save(); }",
    }
    for name, text in sources.items():
        (tmp_path / name).write_text(text)
    initial = pipeline().build(tmp_path)
    (tmp_path / "bridge.js").unlink()
    incremental = pipeline().update(tmp_path, initial, [], ["bridge.js"])
    assert structure(incremental) == structure(pipeline().build(tmp_path))
