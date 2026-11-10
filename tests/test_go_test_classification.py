"""Go test-code classification follows the logical file's _test.go suffix."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("logical,test_code", [
    ("api.go", False), ("api_test.go", True), ("tests/api.go", False),
])
def test_go_test_flags_follow_logical_path(tmp_path, native, logical, test_code):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    path = tmp_path / "staged.tmp"
    names = ["TestPlan", "BenchmarkPlan", "ExamplePlan", "FuzzPlan", "helper"]
    path.write_text("package sample\n" + "\n".join(f"func {name}() {{}}" for name in names))
    graph = Graph()
    extract(path, graph, file_qn="file::sample", source_path=Path(logical))
    for name in names:
        node = graph.node(graph.find_by_qname("file::sample::" + name))
        assert bool(node.properties.get("is_test", False)) is test_code
