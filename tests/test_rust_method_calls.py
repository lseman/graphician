"""Rust method calls retain target names and syntactic receivers."""

import pytest

from graphician.core import Graph
from graphician.extraction import call_resolution


@pytest.mark.parametrize("receiver", ["self", "service", "self.inner"])
def test_rust_method_call_receivers(tmp_path, receiver):
    from graphician._extract.extractors import extract_rust_file as extract
    path = tmp_path / "sample.rs"
    path.write_text(f"struct Api; impl Api {{ fn run(&self) {{ {receiver}.save(); }} }}")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = [(graph.node(src).qualified_name, graph.node(dst).qualified_name,
              edge.properties.get("call_receiver")) for _, src, dst, edge in graph.edges()
             if str(edge.kind) == "calls"]
    assert calls == [("file::sample::Api::run", "call::save", receiver)]


def test_rust_self_method_call_resolves(tmp_path):
    from graphician._extract.extractors import extract_rust_file as extract
    path = tmp_path / "sample.rs"
    path.write_text("struct Api; impl Api { fn run(&self) { self.save(); } fn save(&self) {} }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    call_resolution.resolve_call_placeholders(graph)
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Api::run", "file::sample::Api::save")}
