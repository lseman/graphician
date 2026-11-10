"""Numeric inference evidence survives queries, mutable caches, and storage."""

import json
from dataclasses import asdict

import pytest

from graphician._extract import HAS_RUST, NativeGraph
from graphician.analysis import native as native_module
from graphician.analysis.paths import PathQuery, callers_of, find_paths, find_top_paths
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.persistence import store as store_module
from graphician.persistence.store import GraphStore


def fixture(score=0.7):
    graph = Graph()
    source = graph.add_node(Node.new(NodeKind.FUNCTION, "source"))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, "target"))
    edge = Edge.inferred(EdgeKind.CALLS, score)
    graph.add_edge(source, target, edge)
    return graph, edge, source, target


@pytest.mark.parametrize("native", [False, True])
def test_paths_and_callers_use_numeric_inference_scores(monkeypatch, native):
    if native and not HAS_RUST:
        pytest.skip("native graph unavailable")
    if not native:
        monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    graph, _, source, target = fixture()
    assert find_paths(graph, PathQuery(source, target, min_confidence=0.5)) == [[source, target]]
    assert find_paths(graph, PathQuery(source, target, min_confidence=0.8)) == []
    assert callers_of(graph, target, min_confidence=0.5) == [source]
    assert callers_of(graph, target, min_confidence=0.8) == []
    assert find_top_paths(graph, PathQuery(source, target, min_confidence=0.5))[0].cost == pytest.approx(1 / 0.7)


@pytest.mark.parametrize("score", [True, False, -0.1, 1.1, float("nan"), float("inf"), 10**1000, "0.7", None])
def test_invalid_scores_cannot_promote_an_inferred_edge(score):
    assert Edge.inferred(EdgeKind.CALLS, score).score() == 0
    assert Edge.extracted(EdgeKind.CALLS).score() == 1
    assert Edge.ambiguous(EdgeKind.CALLS).score() == 0


@pytest.mark.parametrize("operation", ["set", "delete", "update", "clear", "pop", "popitem", "union", "replace"])
def test_score_dictionary_changes_invalidate_native_snapshots(operation):
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    graph, edge, source, target = fixture()
    first = native_module.native_graph(graph)
    assert first.paths(source.value, target.value, min_confidence=0.5)
    if operation == "set":
        edge.properties["score"] = 0.2
    elif operation == "delete":
        del edge.properties["score"]
    elif operation == "update":
        edge.properties.update(score=0.2)
    elif operation == "clear":
        edge.properties.clear()
    elif operation == "pop":
        edge.properties.pop("score")
    elif operation == "popitem":
        edge.properties.popitem()
    elif operation == "union":
        edge.properties |= {"score": 0.2}
    else:
        edge.properties = {"score": 0.2}
    second = native_module.native_graph(graph)
    assert second is not first
    assert second.paths(source.value, target.value, min_confidence=0.5) == []


def test_non_score_metadata_preserves_snapshot_and_serialization():
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    graph, edge, _, _ = fixture()
    snapshot = native_module.native_graph(graph)
    edge.properties["reason"] = "import binding"
    edge.properties.update(note="stable")
    assert native_module.native_graph(graph) is snapshot
    assert json.loads(json.dumps(asdict(edge)))["properties"]["score"] == 0.7
    clone = graph.clone()
    clone_edge = next(clone.edges())[3]
    native_module.native_graph(clone)
    clone_edge.properties["score"] = 0.1
    assert edge.score() == 0.7
    assert native_module.native_graph(graph) is snapshot


@pytest.mark.parametrize("native", [False, True])
def test_sqlite_scores_roundtrip_and_incremental_update(tmp_path, monkeypatch, native):
    if native and not HAS_RUST:
        pytest.skip("native graph unavailable")
    if not native:
        for name in ["save_graph_sqlite", "save_graph_incremental_sqlite", "load_graph_sqlite"]:
            monkeypatch.setattr(store_module, name, None)
    graph, edge, _, _ = fixture()
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        assert store._conn.execute("SELECT confidence FROM edges").fetchall()[0][0] == pytest.approx(0.7)
        assert next(store.load_graph().edges())[3].score() == 0.7
        edge.properties["score"] = 0.4
        store.save_graph_incremental(graph)
        assert store._conn.execute("SELECT confidence FROM edges").fetchall()[0][0] == pytest.approx(0.4)
        store._conn.execute("UPDATE edges SET properties='{}', confidence=0.8")
        store._conn.commit()
        assert next(store.load_graph().edges())[3].score() == 0.8


def test_native_constructor_accepts_explicit_scores_and_preserves_legacy_shape():
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    edges = [(0, 1, "calls", "inferred")]
    assert NativeGraph([0, 1], edges, [0.7]).paths(0, 1, min_confidence=0.5) == [[0, 1]]
    assert NativeGraph([0, 1], edges).paths(0, 1, min_confidence=0.5) == []
    for scores in [[], [float("nan")], [-1], [1.1]]:
        with pytest.raises(ValueError, match="confidence_scores"):
            NativeGraph([0, 1], edges, scores)


def test_setdefault_after_score_removal_restores_native_threshold_behavior():
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    graph, edge, source, target = fixture()
    native_module.native_graph(graph)
    del edge.properties["score"]
    previous = native_module.native_graph(graph)
    assert previous.paths(source.value, target.value, min_confidence=0.5) == []
    edge.properties.setdefault("score", 0.9)
    assert native_module.native_graph(graph).paths(source.value, target.value, min_confidence=0.5)


def test_python_pending_transaction_is_visible_to_graph_load(tmp_path):
    graph, _, _, _ = fixture()
    with GraphStore(tmp_path / "pending.db") as store:
        store.save_graph(graph)
        store._conn.execute("UPDATE edges SET confidence=0.9, properties='{}'")
        assert store._conn.in_transaction
        assert next(store.load_graph().edges())[3].score() == 0.9
        store._conn.rollback()
        assert next(store.load_graph().edges())[3].score() == 0.7


@pytest.mark.parametrize("score", [0.0, 0.01, 0.2, 0.8])
def test_pagerank_matches_native_weights_at_low_and_high_scores(monkeypatch, score):
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    from graphician.analysis.centrality import pagerank

    graph, _, source, _ = fixture(score)
    other = graph.add_node(Node.new(NodeKind.FUNCTION, "other"))
    graph.add_edge(source, other, Edge.extracted(EdgeKind.CALLS))
    native = pagerank(graph, iterations=50)
    monkeypatch.setattr(native_module, "native_graph", lambda _: None)
    python = pagerank(graph, iterations=50)
    assert python == pytest.approx(native, abs=1e-6)


def test_legacy_extension_uses_scored_python_fallback_without_repeated_probes(monkeypatch):
    calls = []

    def legacy_constructor(*args):
        calls.append(len(args))
        if len(args) != 2:
            raise TypeError("legacy constructor accepts two arguments")
        return None

    # Simulate the argument rejection from an older extension.
    monkeypatch.setattr(native_module, "NativeGraph", legacy_constructor)
    monkeypatch.setattr(native_module, "HAS_RUST", True)
    graph, _, source, target = fixture()
    assert native_module.native_graph(graph) is None
    assert native_module.native_graph(graph) is None
    assert calls == [3]
    assert find_paths(graph, PathQuery(source, target, min_confidence=0.5)) == [[source, target]]


def test_partial_dictionary_update_failure_still_refreshes_native_snapshot():
    if not HAS_RUST:
        pytest.skip("native graph unavailable")
    graph, edge, source, target = fixture()
    first = native_module.native_graph(graph)
    with pytest.raises(ValueError):
        edge.properties.update([("score", 0.1), ("malformed",)])
    assert edge.score() == 0.1
    assert native_module.native_graph(graph) is not first
    assert native_module.native_graph(graph).paths(source.value, target.value, min_confidence=0.5) == []
