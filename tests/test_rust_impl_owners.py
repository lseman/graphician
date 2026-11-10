"""Trait implementation methods belong to the implementing type."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("generic", [False, True])
def test_rust_trait_impl_methods_do_not_collapse_across_types(tmp_path, native, generic):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    parameters = "<T>" if generic else ""
    source = (f"impl{parameters} Save for First{parameters} {{ fn save(&self) {{ first_work(); }} }}\n"
              f"impl{parameters} Save for Second{parameters} {{ fn save(&self) {{ second_work(); }} }}\n")
    path = tmp_path / "sample.rs"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for owner, call in [("First", "first_work"), ("Second", "second_work")]:
        qname = "file::sample::" + owner + "::save"
        method = graph.find_by_qname(qname)
        assert method is not None
        assert str(graph.node(method).kind) == "method"
        calls = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(method)
                 if str(edge.kind) == "calls"}
        assert calls == {"call::" + call}
    assert graph.find_by_qname("file::sample::Save::save") is None
