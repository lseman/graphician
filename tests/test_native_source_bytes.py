"""Native AST byte offsets refer to the original input, including invalid UTF-8."""

import importlib

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("language,suffix,declaration,qualified", [
    ("javascript", ".js", "function good() { work(); }", "good"),
    ("typescript", ".ts", "function good() { work(); }", "good"),
    ("go", ".go", "package sample\nfunc good() { work() }", "good"),
    ("rust", ".rs", "fn good() { work(); }", "good"),
    ("java", ".java", "class Sample { void good() { work(); } }", "Sample::good"),
    ("cpp", ".cpp", "void good() { work(); }", "good"),
])
@pytest.mark.parametrize("prefix", [b"// invalid: \xff\n", b"/* \xff */ "])
def test_native_offsets_use_original_bytes(tmp_path, language, suffix, declaration, qualified, prefix):
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    module = importlib.import_module("graphician._extract.extractors")
    extract = getattr(module, "extract_" + language + "_file")
    path = tmp_path / ("sample" + suffix)
    path.write_bytes(prefix + declaration.encode())
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    assert graph.find_by_qname("file::sample::" + qualified) is not None
    callers = {graph.node(src).qualified_name for _, src, dst, edge in graph.edges()
               if str(edge.kind) == "calls" and graph.node(dst).qualified_name == "call::work"}
    assert callers == {"file::sample::" + qualified}
    file = graph.node(graph.find_by_qname("file::sample"))
    assert file.properties["parse_has_errors"] is False
