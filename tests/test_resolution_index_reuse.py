"""Pass-local resolver caches retain binding semantics and fan-in evidence."""
from collections import Counter

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction import call_resolution as resolver


@pytest.mark.parametrize('backend', ['native'])
def test_repeated_receivers_reuse_scope_walks_without_crossing_callers_or_passes(monkeypatch, backend):
    resolve = getattr(resolver, '_resolve_call_placeholders_'+backend)
    walks = Counter()
    original = resolver._find_visible_imports
    def counted(graph, source, local, imports):
        walks[source.value, local] += 1
        return original(graph, source, local, imports)
    monkeypatch.setattr(resolver, '_find_visible_imports', counted)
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
    resolver._resolve_call_placeholders_native(graph)
    assert len(seen) == 6 and all(edge[3] == 'calls' for edge in seen)
    assert Counter(edge[2] for edge in seen) == Counter({targets[0].value: 4, targets[1].value: 1, placeholder.value: 1})
