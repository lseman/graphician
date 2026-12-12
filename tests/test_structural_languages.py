"""Structural languages retain lexical ownership beyond the comparison cases."""

from pathlib import Path

import pytest

from graphician.core import EdgeKind, Graph, NodeKind
from graphician.extraction.languages import Language, LanguageRegistry
from graphician.extraction.languages.parsers.structural import extract_file
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.persistence.store import GraphStore

SAMPLES = [
    ("sample.rb", "def leaf; 1; end\ndef root; [1].map { leaf() }; end"),
    ("sample.php", "<?php function leaf() { return 1; } function root() { "
     "return array_map(fn($v) => leaf(), [1]); }"),
    ("sample.cs", "class A { int leaf() => 1; void root() { "
     "System.Func<int> f = () => leaf(); } }"),
    ("sample.kt", "fun leaf() = 1\nfun root() { listOf(1).map { leaf() } }"),
    ("sample.swift", "func leaf() -> Int { 1 }\nfunc root() { let f = { leaf() } }"),
    ("sample.lua", "function leaf() return 1 end\nfunction root() "
     "local f = function() return leaf() end end"),
]


def call_pairs(graph):
    return {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
            for _, src, dst, edge in graph.edges() if edge.kind is EdgeKind.CALLS}


@pytest.mark.parametrize(("filename", "source"), SAMPLES)
def test_callback_calls_belong_to_closures_and_survive_persistence(tmp_path, filename, source):
    path = tmp_path / filename
    path.write_text(source)
    graph = Graph()
    extract_file(path, graph, file_qn=f"file::{filename}", source_path=Path(filename))
    assert not next(n for _, n in graph.nodes() if n.kind is NodeKind.FILE).properties["parse_has_errors"]
    leaf = next(n.qualified_name for _, n in graph.nodes() if n.name == "leaf")
    callers = {src for src, dst in call_pairs(graph) if dst == leaf}
    assert len(callers) == 1
    assert "::<lambda@" in next(iter(callers))
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        assert call_pairs(store.load_graph()) == call_pairs(graph)


@pytest.mark.parametrize(("filename", "source"), [
    ("sample.rb", "def leaf; 1; end\ndef root(leaf); leaf(); end"),
    ("sample.cs", "class A { int leaf() => 1; int root(System.Func<int> leaf) { return leaf(); } }"),
    ("sample.kt", "fun leaf() = 1\nfun root(leaf: () -> Int) = leaf()"),
    ("sample.swift", "func leaf() -> Int { 1 }\nfunc root(leaf: () -> Int) -> Int { leaf() }"),
    ("sample.lua", "function leaf() return 1 end\nfunction root(leaf) return leaf() end"),
])
def test_callable_parameter_does_not_resolve_to_same_named_definition(tmp_path, filename, source):
    (tmp_path / filename).write_text(source)
    graph = ExtractionPipeline(LanguageRegistry(), strict=True).build(tmp_path)
    assert not any(dst.endswith("::leaf") and not dst.startswith("call::")
                   for _, dst in call_pairs(graph))


@pytest.mark.parametrize(("filename", "source"), [
    ("a.rb", "class Base; end\nclass Child < Base; end"),
    ("a.php", "<?php class Base {} class Child extends Base {}"),
    ("a.cs", "class Base {} class Child : Base {}"),
    ("a.kt", "open class Base\nclass Child : Base()"),
    ("a.swift", "class Base {}\nclass Child: Base {}"),
])
def test_pipeline_resolves_base_types(tmp_path, filename, source):
    (tmp_path / filename).write_text(source)
    graph = ExtractionPipeline(LanguageRegistry(), strict=True).build(tmp_path)
    pairs = {(graph.node(src).name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if edge.kind is EdgeKind.INHERITS}
    assert pairs == {("Child", f"file::{filename}::Base")}


def test_selected_language_filters_discovery_and_keeps_relative_paths(tmp_path):
    (tmp_path / "a.rb").write_text("def café; 1; end")
    (tmp_path / "a.lua").write_text("function ignored() end")
    registry = LanguageRegistry(frozenset({Language.RUBY}))
    graph = ExtractionPipeline(registry, strict=True).build(tmp_path)
    node = graph.node(graph.find_by_qname("file::a.rb::café"))
    assert node.source_text == "def café; 1; end"
    assert node.source_uri == "a.rb"
    assert not any(n.source_uri == "a.lua" for _, n in graph.nodes())


@pytest.mark.parametrize(("filename", "source", "namespace", "module"), [
    ("a.rb", 'require "json"\nmodule App; class A; end; end', "App", "json"),
    ("a.php", '<?php namespace App; use Vendor\\Thing; class A {}', "App", "Vendor\\Thing"),
    ("a.cs", 'using System.Text; namespace App; class A {}', "App", "System.Text"),
    ("a.kt", 'package app\nimport foo.bar\nclass A {}', "app", "foo.bar"),
    ("a.swift", 'import Foundation\nclass A {}', "", "Foundation"),
    ("a.lua", 'local thing = require("thing")\nfunction run() end', "", "thing"),
])
def test_namespace_headers_and_static_imports(tmp_path, filename, source, namespace, module):
    path = tmp_path / filename
    path.write_text(source)
    graph = Graph()
    extract_file(path, graph, file_qn=f"file::{filename}", source_path=Path(filename))
    imports = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if edge.kind is EdgeKind.IMPORTS}
    assert imports == {f"module::{module}"}
    if namespace:
        assert graph.find_by_qname(f"file::{filename}::{namespace}::A") is not None
