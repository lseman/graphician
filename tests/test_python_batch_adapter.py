"""Batch extraction honors the same identities and metadata as single calls."""

import json
from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician._extract import python as adapter
from graphician.core import Graph


def canonical(graph):
    nodes = [(node.qualified_name, node.kind.value, node.source_uri, node.line_start,
              node.line_end, node.source_text, node.properties) for _, node in graph.nodes()]
    edges = [(graph.node(source).qualified_name, graph.node(target).qualified_name,
              edge.kind.value, edge.confidence.value, edge.properties)
             for _, source, target, edge in graph.edges()]
    return sorted(map(lambda row: json.dumps(row, sort_keys=True), nodes)), sorted(
        map(lambda row: json.dumps(row, sort_keys=True), edges))


@pytest.mark.parametrize("native", [False, True])
def test_batch_matches_single_extraction_with_custom_identities(tmp_path, monkeypatch, native):
    if native and not HAS_RUST:
        pytest.skip("native extension unavailable")
    if not native:
        monkeypatch.setattr(adapter, "HAS_RUST", False)
    paths, qnames, source_paths = [], {}, {}
    for folder, module in [("left", "json"), ("right", "hashlib")]:
        path = tmp_path / folder / "shared.py"
        path.parent.mkdir()
        path.write_text(f"import {module} as library\ndef run(value):\n    return library.process(value)\n")
        paths.append(path)
        qnames[path] = "custom::" + folder
        source_paths[path] = Path("src") / folder / "shared.py"
    single, batch = Graph(), Graph()
    for path in paths:
        adapter.extract_python_file(path, single, file_qn=qnames[path], source_path=source_paths[path])
    adapter.extract_python_files(paths, batch, file_qns=qnames, source_paths=source_paths)
    assert batch.find_by_qname("custom::left::run") is not None
    assert batch.find_by_qname("custom::right::run") is not None
    assert canonical(batch) == canonical(single)


def test_old_extension_batch_falls_back_before_adding_wrong_identities(tmp_path, monkeypatch):
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    paths = [tmp_path / "left.py", tmp_path / "right.py"]
    for path in paths:
        path.write_text("import json\ndef run(value): return json.dumps(value)\n")
    original = adapter._rust_extract_parallel

    def legacy(records):
        return original([{key: value for key, value in record.items() if key != "file_qn"}
                         for record in records])

    monkeypatch.setattr(adapter, "_rust_extract_parallel", legacy)
    qnames = {path: "custom::" + path.stem for path in paths}
    graph = Graph()
    adapter.extract_python_files(paths, graph, file_qns=qnames)
    assert all(graph.find_by_qname(name + "::run") is not None for name in qnames.values())
    assert not any(node.qualified_name.startswith("file::") for _, node in graph.nodes())


def test_native_batch_default_names_remain_path_based_and_import_nodes_are_synthetic(tmp_path):
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    paths = [tmp_path / "left.py", tmp_path / "right.py"]
    for path in paths:
        path.write_text("import json\ndef run(value): return json.dumps(value)\n")
    graph = Graph()
    adapter.extract_python_files(paths, graph)
    for path in paths:
        assert graph.find_by_qname(f"file::{path}::run") is not None
    module = graph.node(graph.find_by_qname("module::json"))
    assert module.source_uri is None


@pytest.mark.parametrize("record,missing", [({}, "path"), ({"path": "a.py"}, "source")])
def test_raw_native_batch_reports_missing_fields_without_panicking(record, missing):
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    from graphician._extract import extract_python_files

    with pytest.raises(ValueError, match="requires " + missing):
        extract_python_files([record])
