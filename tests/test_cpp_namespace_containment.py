"""Namespace identities and immediate declaration owners agree across backends."""

from itertools import pairwise

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_cpp_namespace_identity_and_containment(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_cpp_file as extract
    else:
        from graphician.extraction.languages.parsers.cpp import extract_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("namespace outer { namespace { class Api { public: void run() {} }; } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    qnames = ["file::sample", "file::sample::outer", "file::sample::outer::__anon",
              "file::sample::outer::__anon::Api", "file::sample::outer::__anon::Api::run"]
    edges = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "defines"}
    assert edges == set(pairwise(qnames))
    for qname in qnames[1:3]:
        node = graph.node(graph.find_by_qname(qname))
        assert str(node.kind) == "module"
        assert node.source_text.startswith("namespace")
