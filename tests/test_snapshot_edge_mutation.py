"""Mutable edge evidence must not silently leave native snapshots stale."""

import copy
import gc
import json
import pickle
import weakref
from dataclasses import asdict

import pytest

from graphician._extract import HAS_RUST, NativeGraph
from graphician.analysis.native import native_graph
from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind

pytestmark = pytest.mark.skipif(not HAS_RUST or NativeGraph is None, reason="native graph unavailable")


def fixture(edge=None):
    graph = Graph()
    source = graph.add_node(Node.new(NodeKind.FUNCTION, "source"))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    edge = Edge.extracted(EdgeKind.CALLS) if edge is None else edge
    eid = graph.add_edge(source, target, edge)
    return graph, edge, eid, source, target


def test_edge_kind_mutation_refreshes_traversal():
    graph, edge, _, source, target = fixture()
    first = native_graph(graph)
    assert first.traverse(source.value, "calls", max_hops=1) == [target.value]
    edge.kind = EdgeKind.IMPORTS
    second = native_graph(graph)
    assert second is not first
    assert second.traverse(source.value, "calls", max_hops=1) == []
    assert second.traverse(source.value, "imports", max_hops=1) == [target.value]
    assert native_graph(graph) is second


def test_shared_edge_refreshes_every_owning_graph():
    edge = Edge.extracted(EdgeKind.CALLS)
    left = fixture(edge)[0]
    right = fixture(edge)[0]
    snapshots = [native_graph(graph) for graph in (left, right)]
    edge.confidence = Confidence.AMBIGUOUS
    assert all(native_graph(graph) is not old for graph, old in zip((left, right), snapshots, strict=True))


def test_graph_clone_observers_are_independent():
    graph, edge, eid, _, _ = fixture()
    original = native_graph(graph)
    clone = graph.clone()
    copied = native_graph(clone)
    clone.edge(eid).confidence = Confidence.AMBIGUOUS
    assert native_graph(graph) is original
    assert native_graph(clone) is not copied
    assert edge.confidence is Confidence.EXTRACTED


def test_detached_edges_do_not_invalidate_a_new_snapshot():
    graph, edge, eid, _, _ = fixture()
    native_graph(graph)
    graph.remove_edge(eid)
    snapshot = native_graph(graph)
    edge.kind = EdgeKind.IMPORTS
    assert native_graph(graph) is snapshot


def test_shared_edge_with_two_ids_keeps_tracking_after_one_is_removed():
    graph, edge, _, source, target = fixture()
    second_id = graph.add_edge(source, target, edge)
    native_graph(graph)
    graph.remove_edge(second_id)
    snapshot = native_graph(graph)
    edge.confidence = Confidence.AMBIGUOUS
    assert native_graph(graph) is not snapshot


def test_observers_do_not_change_equality_serialization_or_graph_lifetime():
    graph, edge, _, _, _ = fixture()
    native_graph(graph)
    expected = Edge.extracted(EdgeKind.CALLS)
    assert edge == expected
    assert json.dumps(asdict(edge)) == json.dumps(asdict(expected))
    assert pickle.loads(pickle.dumps(edge)) == expected
    assert copy.deepcopy(edge) == expected
    owner = weakref.ref(graph)
    del graph
    gc.collect()
    assert owner() is None


def test_assigning_equivalent_edge_values_keeps_the_cached_snapshot():
    graph, edge, _, _, _ = fixture()
    snapshot = native_graph(graph)
    edge.kind = EdgeKind.CALLS
    edge.confidence = Confidence.EXTRACTED
    assert native_graph(graph) is snapshot
