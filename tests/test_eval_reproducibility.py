"""External evaluations must identify their inputs and fail visibly when absent."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.evaluation import run_eval
from graphician.evaluation_retrieval import evaluate_retrieval
from graphician.persistence.store import GraphStore


@pytest.fixture
def checkout(tmp_path):
    root = tmp_path / "arbitrary-checkout-name"
    root.mkdir()
    source = "def persist():\n    return 'database save'\n"
    (root / "app.py").write_text(source)
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::persist")
                   .with_source("app.py", 1, 2).with_source_text(source))
    with GraphStore(root / "graphician.db") as store:
        store.save_graph(graph, {"app.py": hashlib.sha256(source.encode()).hexdigest()})
        store.set_metadata("indexed_commit", "test-revision")
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "example.toml").write_text(
        'name = "example"\nurl = "https://example.com/repo"\ncommit = "test-revision"\n'
        '[[search_queries]]\nquery = "persist"\nrelevant_symbols = ["file::app.py::persist"]\n'
    )
    return root, configs


def test_eval_cli_accepts_external_checkout_and_configs_from_another_cwd(tmp_path, checkout):
    root, configs = checkout
    output = tmp_path / "reports"
    result = subprocess.run(
        [sys.executable, "-m", "graphician", "eval", "--repos", "example",
         "--configs-dir", str(configs), "--repo-path", str(root),
         "--benchmarks", "retrieval_quality", "--output-dir", str(output)],
        cwd=tmp_path, capture_output=True, text=True, check=True,
    )
    payload = json.loads(result.stdout)
    aggregate = payload["results"][-1]["data"]
    assert aggregate["mean_symbol_reciprocal_rank"] == 1
    assert aggregate["corpus_matches_indexed_hashes"] is True
    assert aggregate["graph_revision_matches_config"] is True
    assert list(output.rglob("*.json"))


def test_missing_index_fails_before_creating_reports_or_database(tmp_path, checkout):
    root, configs = checkout
    (root / "graphician.db").unlink()
    output = tmp_path / "reports"
    with pytest.raises(FileNotFoundError, match="missing index"):
        run_eval(["example"], ["retrieval_quality"], output,
                 configs_dir=configs, repo_path=root)
    assert not output.exists()
    assert not (root / "graphician.db").exists()


def test_empty_config_directory_does_not_report_success(tmp_path):
    with pytest.raises(ValueError, match="no evaluation configs"):
        run_eval([], [], tmp_path / "reports", configs_dir=tmp_path)


def test_checkout_override_rejects_ambiguous_multiple_configs(tmp_path, checkout):
    root, configs = checkout
    (configs / "second.toml").write_text(
        'name = "second"\nurl = "https://example.com/repo"\ncommit = "test-revision"\n'
    )
    with pytest.raises(ValueError, match="exactly one"):
        run_eval([], ["retrieval_quality"], tmp_path / "reports",
                 configs_dir=configs, repo_path=root)


def test_source_edits_are_detected_even_when_indexed_revision_matches(checkout):
    root, _ = checkout
    with GraphStore(root / "graphician.db") as store:
        config = {"commit": "test-revision", "search_queries": []}
        original = evaluate_retrieval(root, store, config, [root / "app.py"])[-1]
        (root / "app.py").write_text("def persist():\n    return 'different behavior'\n")
        changed = evaluate_retrieval(root, store, config, [root / "app.py"])[-1]
    assert original["corpus_matches_indexed_hashes"] is True
    assert changed["graph_revision_matches_config"] is True
    assert changed["corpus_matches_indexed_hashes"] is False
    assert changed["changed_corpus_files"] == ["app.py"]
    assert changed["corpus_sha256"] != original["corpus_sha256"]


def test_added_sources_are_reported_as_unindexed(checkout):
    root, _ = checkout
    extra = root / "new.py"
    extra.write_text("pass\n")
    with GraphStore(root / "graphician.db") as store:
        result = evaluate_retrieval(root, store, {"search_queries": []},
                                    [root / "app.py", extra])[-1]
    assert result["unindexed_corpus_files"] == ["new.py"]
    assert result["corpus_matches_indexed_hashes"] is False


def test_required_symbol_coverage_is_independent_of_query_scores(checkout):
    root, _ = checkout
    config = {"search_queries": [], "required_symbols": [
        "file::app.py::persist", "missing", "file::app.py::persist",
    ]}
    with GraphStore(root / "graphician.db") as store:
        result = evaluate_retrieval(root, store, config, [root / "app.py"])[-1]
    assert result["required_symbol_count"] == 2
    assert result["extracted_required_symbol_count"] == 1
    assert result["missing_required_symbols"] == ["missing"]
    assert result["required_symbol_coverage"] == 0.5
    assert result["mrr"] is None


@pytest.mark.parametrize("required", ["persist", [None], [""]])
def test_required_symbols_validate_labels(checkout, required):
    root, _ = checkout
    with GraphStore(root / "graphician.db") as store, pytest.raises(ValueError, match="required_symbols"):
        evaluate_retrieval(root, store, {"required_symbols": required}, [root / "app.py"])
