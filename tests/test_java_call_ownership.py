"""Deferred Java bodies must not contribute calls to an enclosing method."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("deferred,extra", [
    ("Runnable task = () -> deferred();", set()),
    ("class Local { void nested() { deferred(); } }", set()),
    ("Runnable task = new Runnable() { public void run() { deferred(); } };", set()),
    ("Runnable task = new Runnable() { { prepare(); } public void run() { deferred(); } };",
     {"call::prepare"}),
])
def test_java_deferred_calls_do_not_leak_to_enclosing_method(tmp_path, native, deferred, extra):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    path = tmp_path / "Api.java"
    path.write_text("class Api { void run() { " + deferred + " immediate(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    caller = graph.find_by_qname("file::sample::Api::run")
    targets = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(caller)
               if str(edge.kind) == "calls"}
    assert targets == {"call::immediate"} | extra
