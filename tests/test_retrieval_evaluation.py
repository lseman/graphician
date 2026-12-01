"""Retrieval scores use exact labels, common corpora, and actual source costs."""

from __future__ import annotations

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.evaluation import _agent_baseline, _search_quality, _token_efficiency
from graphician.evaluation_retrieval import _LexicalBaseline, evaluate_retrieval, ranking_metrics
from graphician.persistence.store import GraphStore


def test_metrics_deduplicate_and_use_all_relevant_labels():
    scores = ranking_metrics(["irrelevant", "a", "a", "b"], {"a", "b"})
    assert scores["reciprocal_rank"] == 0.5
    assert scores["recall_at_1"] == 0
    assert scores["recall_at_5"] == 1
    assert scores["precision_at_5"] == 0.4
    assert 0 < scores["ndcg_at_5"] < 1


def fixture_store(tmp_path):
    graph = Graph()
    for file, text, symbol in (("save.py", "def persist():\n    return 'database save'\n", "persist"),
                               ("view.py", "def display():\n    return 'user interface'\n", "display")):
        (tmp_path / file).write_text(text)
        graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{file}::{symbol}")
                       .with_source(file, 1, 2).with_source_text(text))
    store = GraphStore(tmp_path / "graph.db")
    store.save_graph(graph)
    return store


def test_real_queries_report_recall_baseline_cost_and_latency(tmp_path):
    with fixture_store(tmp_path) as store:
        rows = evaluate_retrieval(tmp_path, store, {"search_queries": [
            {"query": "persist", "relevant_files": ["save.py"]},
        ]}, list(tmp_path.glob("*.py")))
    row, aggregate = rows
    assert row["label_status"] == "labeled"
    assert row["graph_files"][0] == "save.py"
    assert row["lexical_files"][0] == "save.py"
    assert row["bm25_files"][0] == "save.py"
    assert row["graph_recall_at_1"] == row["lexical_recall_at_1"] == 1
    assert row["graph_context_tokens_estimate"] > 0
    assert row["lexical_context_tokens_estimate"] > 0
    assert row["graph_warm_retrieval_ms"] >= 0
    assert row["lexical_retrieval_ms"] >= 0
    assert row["bm25_recall_at_1"] == 1
    assert row["bm25_retrieval_ms"] >= 0
    assert row["bm25_budgeted_context"][1]["recall"] == 1
    assert aggregate["evaluated_query_count"] == 1
    assert aggregate["evaluation_kind"] == "file_retrieval"
    assert aggregate["baseline"] in {"rg_literal_match_count", "python_literal_match_count"}
    assert aggregate["bm25_baseline"] == "file_bm25"
    assert aggregate["bm25_build_ms"] >= 0
    assert aggregate["mean_bm25_reciprocal_rank"] == 1
    assert aggregate["mean_bm25_recall_at_8000_tokens_estimate"] == 1


def test_legacy_labels_do_not_accept_similar_names_or_ambiguous_symbols(tmp_path):
    with fixture_store(tmp_path) as store:
        graph = store.load_graph()
        graph.add_node(Node.new(NodeKind.FUNCTION, "file::view.py::persist").with_source("view.py", 1, 2))
        store.save_graph(graph)
        rows = evaluate_retrieval(tmp_path, store, {"search_queries": [
            {"query": "persist", "expected": "pers"},
            {"query": "persist", "expected": "persist"},
            {"query": "persist", "relevant_files": ["missing.py"]},
        ]}, list(tmp_path.glob("*.py")))
    assert [row["label_status"] for row in rows[:-1]] == [
        "missing_label", "ambiguous_label", "missing_label",
    ]
    assert rows[-1]["evaluated_query_count"] == 0
    assert rows[-1]["skipped_query_count"] == 3
    assert rows[-1]["mrr"] is None
    assert rows[-1]["mean_bm25_reciprocal_rank"] is None
    assert rows[-1]["mean_bm25_recall_at_8000_tokens_estimate"] is None


@pytest.mark.parametrize("runner", [_search_quality, _agent_baseline, _token_efficiency])
def test_compatibility_benchmarks_report_actual_query_counts_without_fake_success(tmp_path, runner):
    with fixture_store(tmp_path) as store:
        aggregate = runner(tmp_path, store, {"search_queries": []})[-1]
    assert aggregate["query_count"] == 0
    assert aggregate["mrr"] is None
    assert aggregate["evaluation_kind"] == "file_retrieval"


def test_python_lexical_fallback_is_labeled_and_uses_same_corpus(tmp_path, monkeypatch):
    (tmp_path / "first.py").write_text("persist persist")
    (tmp_path / "second.py").write_text("persist")
    (tmp_path / "ignored.py").write_text("persist " * 100)
    monkeypatch.setattr("graphician.evaluation_retrieval.shutil.which", lambda _: None)
    baseline = _LexicalBaseline(tmp_path, [tmp_path / "first.py", tmp_path / "second.py"])
    assert baseline.name == "python_literal_match_count"
    assert baseline.search("persist", 20) == ["first.py", "second.py"]


def test_source_corpus_respects_git_ignores(tmp_path):
    import subprocess

    from graphician.evaluation import _source_files

    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("nested_repos/\n")
    (tmp_path / "app.py").write_text("pass\n")
    nested = tmp_path / "nested_repos"
    nested.mkdir()
    (nested / "noise.py").write_text("pass\n")
    assert _source_files(tmp_path) == [tmp_path / "app.py"]


def test_source_corpus_prunes_generated_directories_without_git(tmp_path, monkeypatch):
    from graphician.evaluation import _source_files

    monkeypatch.setattr("graphician.evaluation.shutil.which", lambda _: None)
    (tmp_path / "app.py").write_text("pass\n")
    generated = tmp_path / ".venv"
    generated.mkdir()
    (generated / "noise.py").write_text("pass\n")
    assert _source_files(tmp_path) == [tmp_path / "app.py"]


def test_definition_provenance_detects_changed_extraction_with_identical_source(tmp_path):
    from graphician.evaluation_retrieval import _definition_provenance

    with fixture_store(tmp_path) as store:
        before = evaluate_retrieval(tmp_path, store, {"search_queries": []}, list(tmp_path.glob("*.py")))[-1]
        graph = store.load_graph()
        node = graph.node(graph.find_by_qname("file::save.py::persist"))
        node.properties["leading_comments"] = "Rotate encryption keys."
        store.save_graph(graph)
        after = evaluate_retrieval(tmp_path, store, {"search_queries": []}, list(tmp_path.glob("*.py")))[-1]
        assert before["corpus_sha256"] == after["corpus_sha256"]
        assert before["definitions_sha256"] != after["definitions_sha256"]
        assert before["graph_node_count"] == after["graph_node_count"] == 2
        assert before["source_record_count"] == after["source_record_count"] == 2
        # A new graph with different IDs and insertion order has the same records.
        reordered = Graph()
        removed = reordered.add_node(Node.new(NodeKind.FUNCTION, "unused"))
        reordered.remove_node(removed)
        for _, definition in reversed(list(graph.nodes())):
            reordered.add_node(definition)
        assert _definition_provenance(reordered, tmp_path)["definitions_sha256"] == after["definitions_sha256"]
        graph.remove_node(graph.find_by_qname("file::save.py::persist"))
        assert _definition_provenance(graph, tmp_path)["definitions_sha256"] != after["definitions_sha256"]


@pytest.mark.parametrize("stub", [False, True])
def test_explicit_file_labels_count_missing_extraction_as_symbol_retrieval_failure(tmp_path, stub):
    with fixture_store(tmp_path) as store:
        path = tmp_path / "save.py"
        path.write_text(path.read_text() + "def hidden():\n    return 'hidden behavior'\n")
        symbol = "file::save.py::hidden"
        if stub:
            graph = store.load_graph()
            graph.add_node(Node.new(NodeKind.FUNCTION, symbol)
                           .with_source("save.py", 3, 4).with_property("_stub", True))
            store.save_graph(graph)
        rows = evaluate_retrieval(tmp_path, store, {"required_symbols": [symbol], "search_queries": [
            {"query": "persist", "relevant_files": ["save.py"],
             "relevant_symbols": ["file::save.py::persist"]},
            {"query": "hidden", "relevant_files": ["save.py"],
             "relevant_symbols": [symbol]},
        ]}, list(tmp_path.glob("*.py")))
    successful, missing, aggregate = rows
    assert successful["symbol_reciprocal_rank"] == 1.0
    assert missing["label_status"] == "labeled"
    assert missing["unavailable_symbols"] == [symbol]
    assert missing["symbol_reciprocal_rank"] == 0.0
    assert missing["lexical_reciprocal_rank"] == 1.0
    assert aggregate["evaluated_query_count"] == 2
    assert aggregate["symbol_evaluated_query_count"] == 2
    assert aggregate["skipped_query_count"] == 0
    assert aggregate["queries_with_unavailable_symbols"] == 1
    assert aggregate["mean_symbol_reciprocal_rank"] == 0.5
    assert aggregate["missing_required_symbols"] == [symbol]
    assert aggregate["required_symbol_coverage"] == 0.0
