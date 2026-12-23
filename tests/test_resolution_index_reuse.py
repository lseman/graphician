"""Pass-local resolver caches retain binding semantics and fan-in evidence."""
from collections import Counter

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction import call_resolution as resolver
from graphician.extraction.import_resolution import ImportVisibility


def test_repeated_receivers_reuse_scope_walks_without_crossing_callers_or_passes(monkeypatch):
    resolve = resolver.resolve_call_placeholders
    walks = Counter()
    original = ImportVisibility._find
    def counted(self, source, local):
        walks[source.value, local] += 1
        return original(self, source, local)
    monkeypatch.setattr(ImportVisibility, '_find', counted)
    for owner in ('Store', 'Other'):
        graph = Graph()
        caller = graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::run')
            .with_source('app.py', 1, 3).with_source_text(f'def run(store: {owner}): pass'))
        expected = []
        for method in ('persist', 'remove'):
            placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, 'call::'+method))
            for _ in range(8):
                graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS).with_property('call_receiver', 'store'))
            for kind in ('Store', 'Other'):
                candidate = graph.add_node(Node.new(NodeKind.METHOD, f'file::types.py::{kind}::{method}').with_source('types.py', 1, 3))
                if kind == owner:
                    expected.append(candidate)
        previous = walks[caller.value, 'store']
        resolve(graph)
        assert walks[caller.value, 'store'] == previous+1
        assert {target for target, edge in graph.out_neighbors(caller) if edge.kind is EdgeKind.CALLS} == set(expected)


def test_native_transfer_keeps_all_call_fanin_and_omits_noncall_edges(monkeypatch):
    graph = Graph()
    caller = graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::run').with_source('app.py', 1, 2))
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, 'call::execute'))
    graph.add_edge(caller, placeholder, Edge.ambiguous(EdgeKind.CALLS))
    targets = []
    for prefix, count in [('a', 4), ('b', 1)]:
        target = graph.add_node(Node.new(NodeKind.FUNCTION, f'file::{prefix}/api.py::execute').with_source(f'{prefix}/api.py', 1, 2))
        targets.append(target)
        graph.add_edge(caller, target, Edge.extracted(EdgeKind.DEFINES))
        for i in range(count):
            source = graph.add_node(Node.new(NodeKind.FUNCTION, f'file::seed.py::{prefix}{i}').with_source('seed.py', 1, 2))
            graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    native = resolver.plan_call_resolution
    seen = []
    def plan(nodes, edges, *args):
        seen.extend(edges)
        return native(nodes, edges, *args)
    monkeypatch.setattr(resolver, 'plan_call_resolution', plan)
    resolver.resolve_call_placeholders(graph)
    assert len(seen) == 6 and all(edge[3] == 'calls' for edge in seen)
    assert Counter(edge[2] for edge in seen) == Counter({targets[0].value: 4, targets[1].value: 1, placeholder.value: 1})


@pytest.mark.parametrize(
    ("source", "receiver", "expected"),
    [
        ("my_store: Other, store_id: Other", "store", None),
        ("πstore: Other, store :  &mut crate::Store", "store", "Store"),
        ("store: str, store: Store", "store", "Store"),
        ("objXstore: Wrong, obj.store: Store", "obj.store", "Store"),
        ("items[0]: Record", "items[0]", "Record"),
    ],
)
def test_receiver_annotations_match_literal_names_and_boundaries(source, receiver, expected):
    assert resolver._infer_type_from_annotations(source, receiver) == expected


def test_visibility_reuses_parent_scopes_without_leaking_sibling_shadowing():
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FILE, "file::app.py").with_source("app.py", 1, 9))
    outer = Node.new(NodeKind.FUNCTION, "file::app.py::outer").with_source("app.py", 1, 9)
    graph.add_node(outer)
    left = Node.new(NodeKind.FUNCTION, "file::app.py::outer::left").with_source("app.py", 2, 4)
    right = Node.new(NodeKind.FUNCTION, "file::app.py::outer::right").with_source("app.py", 5, 7)
    left_id = graph.add_node(left.with_property("local_bindings", ["service"]))
    right_id = graph.add_node(right)
    imports = {("app.py", "service"): [("backend", "service")]}

    visibility = ImportVisibility(graph, imports)
    assert visibility.lookup(left_id, "service") == ([], left.qualified_name)
    assert visibility.lookup(right_id, "service") == ([("backend", "service")], None)

    outer.properties["reassigned_bindings"] = ["service"]
    assert ImportVisibility(graph, imports).lookup(right_id, "service") == ([], outer.qualified_name)


def test_shared_indexes_require_matching_import_owners_and_bindings():
    def snapshot(path, imported):
        graph = Graph()
        file = graph.add_node(Node.new(NodeKind.FILE, "file::custom").with_source(path, 1, 2))
        module = graph.add_node(Node.new(NodeKind.MODULE, "module::storage"))
        edge = Edge.extracted(EdgeKind.IMPORTS).with_property("module_path", "storage")
        graph.add_edge(file, module, edge.with_property("imported_symbols", {"open": imported}))
        return graph

    old = snapshot("a.py", "read")
    shared = resolver.shared_resolution_indexes(old, snapshot("a.py", "read"))
    assert shared is not None
    assert shared.imports["a.py", "open"] == [("storage", "read")]
    assert resolver.shared_resolution_indexes(old, snapshot("b.py", "read")) is None
    assert resolver.shared_resolution_indexes(old, snapshot("a.py", "write")) is None
