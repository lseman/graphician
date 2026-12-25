"""Behavior retrieval applies query-aware source preferences consistently."""

import pytest

from graphician.analysis.search import hybrid_search
from graphician.analysis.search.fusion import _is_test_file_path
from graphician.core import Graph, Node, NodeKind


def add(graph, path, body, name="perform"):
    return graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{path}::{name}")
                          .with_source(path, 1, 3).with_source_text(body))


def test_behavior_queries_prefer_implementation_with_equal_term_coverage():
    graph = Graph()
    test = add(graph, "tests/handler.py", "rotate encryption keys")
    implementation = add(graph, "code/handler.py", "rotate encryption keys")
    results = hybrid_search(graph, "rotate encryption keys")["results"]
    assert results[0]["id"] == implementation.value
    assert "noise_penalty" not in results[0]["reasons"]
    assert results[1]["id"] == test.value
    assert "noise_penalty" in results[1]["reasons"]


@pytest.mark.parametrize("directory", ["tests", "examples", "generated", "legacy", "benchmarks"])
def test_explicit_source_requests_keep_the_requested_content(directory):
    graph = Graph()
    wanted = add(graph, f"{directory}/handler.py", "rotate encryption keys")
    add(graph, "code/handler.py", "rotate encryption keys")
    result = hybrid_search(graph, f"{directory} rotate encryption keys")["results"][0]
    assert result["id"] == wanted.value
    assert "noise_penalty" not in result["reasons"]


def test_complete_term_coverage_still_beats_partial_implementation_match():
    graph = Graph()
    wanted = add(graph, "tests/handler.py", "rotate encryption keys")
    add(graph, "code/handler.py", "encryption keys " * 100)
    assert hybrid_search(graph, "rotate encryption keys")["results"][0]["id"] == wanted.value


def test_exact_test_symbol_lookup_remains_first():
    graph = Graph()
    wanted = add(graph, "tests/handler.py", "rotate encryption keys", "test_rotate_keys")
    add(graph, "code/handler.py", "test_rotate_keys " * 100)
    assert hybrid_search(graph, "test_rotate_keys")["results"][0]["id"] == wanted.value


@pytest.mark.parametrize("path", [
    "tests/helpers.py", "test/fixtures.ts", "src/__tests__/handler.tsx",
    "pkg/handler_test.go", "pkg/handler.spec.ts", "test_handler.py", "spec_handler.rb",
    r"C:\project\tests\helper.py",
])
def test_test_path_conventions(path):
    assert _is_test_file_path(path)


@pytest.mark.parametrize("path", [
    "src/latest_version.py", "src/contest_handler.py", "src/testimonials.py",
    "src/specification.py", "src/testing_tools.py", "src/latest/helper.py",
])
def test_production_names_do_not_accidentally_trigger_test_penalties(path):
    assert not _is_test_file_path(path)

@pytest.mark.parametrize("folder", ["benchmarks", "bench", "benches"])
def test_implementation_beats_benchmark_with_same_description(folder):
    graph = Graph()
    add(graph, f"{folder}/handler.py", "rotate encryption keys")
    wanted = add(graph, "src/handler.py", "rotate encryption keys")
    results = hybrid_search(graph, "rotate encryption keys")["results"]
    assert results[0]["id"] == wanted.value
    assert "noise_penalty" in results[1]["reasons"]
