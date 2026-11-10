"""Labeled graph checks separate wrong edges from unavailable extraction evidence."""

import hashlib

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.evaluation import _call_coverage, run_eval
from graphician.evaluation_calls import evaluate_calls
from graphician.persistence.store import GraphStore


@pytest.fixture
def indexed(tmp_path):
    source = tmp_path / "app.py"
    source.write_text("def run(): pass\ndef wanted(): pass\ndef wrong(): pass\n")
    graph = Graph()
    file = graph.add_node(Node.new(NodeKind.FILE, "file::app.py").with_source("app.py", 1, 3))
    ids = {name: graph.add_node(Node.new(NodeKind.FUNCTION, name).with_source("app.py", 1, 3))
           for name in ("run", "wanted", "wrong")}
    graph.add_edge(file, ids["run"], Edge.extracted(EdgeKind.DEFINES))
    graph.add_edge(ids["run"], ids["wanted"], Edge.inferred(EdgeKind.CALLS, 0.7))
    graph.add_edge(ids["run"], ids["wanted"], Edge.extracted(EdgeKind.CALLS))
    store = GraphStore(tmp_path / "graphician.db")
    store.save_graph(graph, {"app.py": hashlib.sha256(source.read_bytes()).hexdigest()})
    yield store, source
    store.close()


def test_labeled_pairs_use_calls_only_and_report_all_outcomes(tmp_path, indexed):
    store, source = indexed
    checks = [
        {"caller": "run", "callee": "wanted"},
        {"caller": "run", "callee": "wrong"},
        {"caller": "wanted", "callee": "run", "expected": False},
        {"caller": "run", "callee": "wanted", "expected": False},
    ]
    # Duplicate labels would give arbitrary extra weight to a selected edge.
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_calls(tmp_path, store, {"call_checks": checks}, [source])
    checks[-1] = {"caller": "wrong", "callee": "run", "expected": False}
    rows = evaluate_calls(tmp_path, store, {"call_checks": checks}, [source])
    assert len(rows[0]["matching_edges"]) == 2
    summary = rows[-1]
    assert summary["true_positive"] == 1
    assert summary["false_negative"] == 1
    assert summary["true_negative"] == 2
    assert summary["check_pass_rate"] == 0.75
    assert summary["labeled_positive_recall"] == 0.5
    assert summary["labeled_pair_precision"] == 1
    assert summary["corpus_matches_indexed_hashes"] is True


def test_missing_symbols_do_not_make_negative_checks_pass(tmp_path, indexed):
    store, source = indexed
    row, summary = evaluate_calls(tmp_path, store, {"call_checks": [
        {"caller": "run", "callee": "absent", "expected": False},
    ]}, [source])
    assert row["status"] == "unavailable_symbols"
    assert row["passed"] is None
    assert summary["check_pass_rate"] == 0
    assert summary["evaluated_accuracy"] is None
    assert summary["unavailable_check_count"] == 1


def test_empty_labels_do_not_report_perfect_accuracy(tmp_path, indexed):
    store, source = indexed
    summary = evaluate_calls(tmp_path, store, {}, [source])[-1]
    assert summary["check_count"] == 0
    assert summary["check_pass_rate"] is None
    assert summary["labeled_pair_precision"] is None


@pytest.mark.parametrize("checks", ["wrong", [{}], [{"caller": "run", "callee": "wanted", "expected": 1}]])
def test_invalid_call_labels_fail_visibly(tmp_path, indexed, checks):
    store, source = indexed
    with pytest.raises(ValueError):
        evaluate_calls(tmp_path, store, {"call_checks": checks}, [source])


def test_call_coverage_does_not_count_defines_or_other_relationships(tmp_path, indexed):
    store, _ = indexed
    summary = _call_coverage(tmp_path, store, {})[-1]
    assert summary["with_callers"] == 1
    assert summary["with_callees"] == 1


def test_call_accuracy_is_available_through_eval_runner(tmp_path, indexed):
    _, _source = indexed
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "fixture.toml").write_text('name="fixture"\nurl="https://example.com/repo"\ncommit="fixture"\n'
                                           '[[call_checks]]\ncaller="run"\ncallee="wanted"\n')
    results = run_eval(["fixture"], ["call_accuracy"], tmp_path / "reports",
                       configs_dir=configs, repo_path=tmp_path)
    assert results[-1]["data"]["check_pass_rate"] == 1


def test_labeled_false_positive_is_counted(tmp_path, indexed):
    store, source = indexed
    summary = evaluate_calls(tmp_path, store, {"call_checks": [
        {"caller": "run", "callee": "wanted", "expected": False},
    ]}, [source])[-1]
    assert summary["false_positive"] == 1
    assert summary["check_pass_rate"] == 0
    assert summary["labeled_pair_precision"] == 0
