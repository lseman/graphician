"""Rust, Java and C++ expose syntax recovery without dropping valid definitions."""

import importlib

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph
from graphician.interfaces.cli.response import tool_response
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("language,suffix,source,good", [
    ("rust", ".rs", "fn good() {}\n", "good"),
    ("java", ".java", "class Sample { void good() {} }\n", "Sample::good"),
    ("cpp", ".cpp", "void good() {}\n", "good"),
])
@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("broken", [False, True])
def test_remaining_language_diagnostics(tmp_path, language, suffix, source, good, native, broken):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        module = importlib.import_module("graphician._extract.extractors")
        extract = getattr(module, "extract_" + language + "_file")
    else:
        module = importlib.import_module("graphician.extraction.languages.parsers." + language)
        extract = module.extract_file
    path = tmp_path / ("sample" + suffix)
    invalid = "int broken = ;\n" if language == "cpp" else "@ @ @ ;\n"
    path.write_text(source + (invalid * 32 if broken else ""))
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    assert graph.find_by_qname("file::sample::" + good) is not None
    file = graph.node(graph.find_by_qname("file::sample"))
    properties = file.properties
    assert properties["parse_has_errors"] is broken
    if broken:
        assert properties["parse_error_count"] > 0
        assert 1 <= len(properties["parse_error_samples"]) <= 8
        assert all(sample["start_line"] >= 2 for sample in properties["parse_error_samples"])
    else:
        assert properties["parse_error_count"] == 0
        assert properties["parse_error_samples"] == []
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    report = tool_response(str(database), "status", {"no_hints": True})["parsing"]
    assert report["checked_files"] == 1
    assert report["unchecked_files"] == 0
    assert report["files_with_errors"] == int(broken)
    assert report["error_nodes"] == properties["parse_error_count"]
