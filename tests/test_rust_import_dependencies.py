"""Rust use trees preserve full imported paths without importing comments/aliases."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
def test_rust_use_tree_dependencies(tmp_path, native):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_rust_file as extract
    else:
        from graphician.extraction.languages.parsers.rust import extract_file as extract
    path = tmp_path / "sample.rs"
    path.write_text('''use std::{self, fmt, collections::{HashMap as Map, /* note */ HashSet}};
use crate::models::*;
use super::Item as _;
''')
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    expected = {"std", "std::fmt", "std::collections::HashMap", "std::collections::HashSet",
                "crate::models::*", "super::Item"}
    imports = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "imports"}
    assert imports == {"module::" + name for name in expected}
    for name in imports:
        assert graph.node(graph.find_by_qname(name)).source_uri is None
