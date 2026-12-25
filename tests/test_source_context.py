"""Source excerpts retain relevant lines, true evidence, and charged metadata."""

from __future__ import annotations

import json
import math

import pytest

from graphician.analysis.context_pack import build_context_pack
from graphician.analysis.source_excerpts import fit_excerpt
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.core.edge import Confidence
from graphician.interfaces.cli.response import tool_response
from graphician.persistence.store import GraphStore


def add_source(graph, name, lines, start=1):
    return graph.add_node(Node.new(NodeKind.FUNCTION, f"file::app.py::{name}")
                          .with_source("app.py", start, start + len(lines) - 1)
                          .with_source_text("".join(lines)))


def assert_budget(pack, budget):
    counts = [math.ceil(len(json.dumps(record).encode()) / 4) for record in pack["context_pack"]]
    assert counts == [record["token_count"] for record in pack["context_pack"]]
    assert sum(counts) == pack["total_tokens"] <= budget


def test_query_pack_selects_late_relevant_lines_and_preserves_offsets():
    graph = Graph()
    lines = [f"    value_{i} = {i}\n" for i in range(400)]
    lines[350] = "    renew_lease(deadline)\n"
    add_source(graph, "process", lines, start=100)
    result = build_context_pack(graph, "renew lease deadline", token_budget=600)
    assert result["context_pack"]
    record = result["context_pack"][0]
    assert record["source_truncated"]
    assert record["line_start"] <= 450 <= record["line_end"]
    assert record["content"] == "".join(lines[record["line_start"] - 100:record["line_end"] - 99])
    assert "renew_lease(deadline)" in record["content"]
    assert_budget(result, 600)


def test_oversized_first_candidate_does_not_starve_smaller_source(monkeypatch):
    graph = Graph()
    add_source(graph, "large", ["x" * 10000])
    add_source(graph, "small", ["def small(): return 'lease'\n"], start=5)
    monkeypatch.setattr("graphician.analysis.search.hybrid_search", lambda *a, **k: {
        "results": [{"qualified_name": f"file::app.py::{name}"} for name in ("large", "small")],
    })
    result = build_context_pack(graph, "lease", token_budget=300)
    assert [record["name"] for record in result["context_pack"]] == ["small"]
    assert_budget(result, 300)


def test_context_evidence_filters_non_call_and_ambiguous_edges(monkeypatch):
    graph = Graph()
    seed = add_source(graph, "seed", ["def seed(): pass\n"])
    called = add_source(graph, "called", ["def called(): pass\n"], start=5)
    test = add_source(graph, "test_seed", ["def test_seed(): seed()\n"], start=10)
    defined = add_source(graph, "defined", ["def defined(): pass\n"], start=15)
    ambiguous = add_source(graph, "ambiguous", ["def ambiguous(): pass\n"], start=20)
    graph.add_edge(seed, called, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(seed, test, Edge.extracted(EdgeKind.TESTED_BY))
    graph.add_edge(seed, defined, Edge.extracted(EdgeKind.DEFINES))
    graph.add_edge(seed, ambiguous, Edge(kind=EdgeKind.CALLS, confidence=Confidence.AMBIGUOUS))
    monkeypatch.setattr("graphician.analysis.search.hybrid_search", lambda *a, **k: {
        "results": [{"qualified_name": "file::app.py::seed"}],
    })
    result = build_context_pack(graph, "seed", token_budget=2000)
    records = {record["name"]: record for record in result["context_pack"]}
    assert set(records) == {"seed", "called", "test_seed"}
    assert records["called"]["evidence"] == ["out:calls:file::app.py::seed"]
    assert records["test_seed"]["evidence"] == ["out:tested_by:file::app.py::seed"]


def test_query_context_tool_returns_source_and_rejects_retired_target_api(tmp_path):
    graph = Graph()
    add_source(graph, "renew_lease", ["def renew_lease(): return 'deadline'\n"])
    database = tmp_path / "graphician.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    result = tool_response(str(database), "context_pack", {"query": "renew lease", "token_budget": 500})
    assert result["context_pack"][0]["line_start"] == 1
    assert "renew_lease" in result["context_pack"][0]["content"]
    assert_budget(result, 500)
    legacy = tool_response(str(database), "context_pack", {"target": "file::app.py::renew_lease"})
    assert "requires a query" in legacy["error"]
    from graphician.interfaces.transport.mcp import GraphicianMCP

    mcp = GraphicianMCP(str(database))
    via_mcp = mcp._dispatch_tool("context_pack", {"query": "renew lease", "token_budget": 500})
    assert via_mcp["context_pack"] == result["context_pack"]


def test_escaped_unicode_and_metadata_are_charged_and_source_is_not_mutated():
    record = {"qualified_name": "é" * 100, "content": "🌍\n" * 100,
              "line_start": 5, "line_end": 104, "source_truncated": False,
              "token_count": 0}
    assert fit_excerpt(record, "", 10) is None
    result = fit_excerpt(record, "", 400)
    assert result is not None
    assert result["token_count"] == math.ceil(len(json.dumps(result).encode()) / 4) <= 400
    assert result["content"] == "🌍\n" * (result["line_end"] - result["line_start"] + 1)
    assert record["content"] == "🌍\n" * 100
    assert record["token_count"] == 0


def test_indexed_character_cap_fragment_is_not_reported_as_a_complete_line():
    graph = Graph()
    node = Node.new(NodeKind.FUNCTION, "file::app.py::lease")
    graph.add_node(node.with_source("app.py", 10, 100)
                   .with_source_text("def lease():\n    renew()\n    incomplete_frag"))
    result = build_context_pack(graph, "lease", token_budget=2000)
    record = result["context_pack"][0]
    assert record["line_start"] == 10
    assert record["line_end"] == 11
    assert record["content"] == "def lease():\n    renew()\n"
    assert record["source_truncated"]


def test_source_span_verifier_rejects_wrong_offsets_and_partial_lines(tmp_path):
    from evaluate.benchmark_source_context import _source_lines

    (tmp_path / "app.py").write_text("class App:\n    def run():\n        return 123\n")
    record = {"source_uri": "app.py", "content": "def run():\n        return 123\n",
              "line_start": 2, "line_end": 3}
    assert _source_lines(tmp_path, record) == ("app.py", {2, 3})
    assert _source_lines(tmp_path, {**record, "line_start": 1}) is None
    assert _source_lines(tmp_path, {**record, "content": "def run():\n        return 12"}) is None
    assert _source_lines(tmp_path, {**record, "line_end": 4}) is None


@pytest.mark.parametrize("budget,items", [(-1, 20), (32001, 20), (1000, -1), (1000, 101)])
def test_context_pack_rejects_invalid_limits(budget, items):
    with pytest.raises(ValueError):
        build_context_pack(Graph(), "query", token_budget=budget, max_items=items)


def test_descriptive_pack_shares_budget_and_keeps_relevant_lines():
    graph = Graph()
    for i in range(5):
        lines = ["    work_with_some_data()\n"] * 150
        lines[90] = "    renew_lease(deadline)\n"
        add_source(graph, f"worker_{i}", lines, start=1 + i * 200)
    result = build_context_pack(graph, "renew lease deadline", token_budget=2400)
    assert_budget(result, 2400)
    assert result["total_items"] == 5
    for item in result["context_pack"]:
        assert "renew_lease(deadline)" in item["content"]
        assert item["source_truncated"]


def test_descriptive_pack_avoids_unnecessary_truncation():
    graph = Graph()
    add_source(graph, "process", ["    renew_lease(deadline)\n"] * 100)
    add_source(graph, "check", ["    renew_lease(deadline)\n"], start=120)
    result = build_context_pack(graph, "renew lease deadline", token_budget=1200)
    assert_budget(result, 1200)
    assert result["total_items"] == 2
    assert not any(item["source_truncated"] for item in result["context_pack"])


def test_lazy_selection_reconsiders_leader_and_skips_uncompetitive_sources(monkeypatch):
    from graphician.analysis import context_pack

    items = {
        name: context_pack.ContextItem(
            qualified_name=name, name=name, kind="function", source_uri="app.py",
            content=name, priority=priority,
        )
        for name, priority in [("worker", 103.5), ("lease", 98), ("irrelevant", 1)]
    }
    calls = []
    original = context_pack._compute_relevance

    def score(item, query):
        calls.append(item.name)
        return original(item, query)

    monkeypatch.setattr(context_pack, "_compute_relevance", score)
    selected = context_pack._select_diverse(items, "lease", 1000, 1)
    assert [item.name for item in selected] == ["lease"]
    assert calls == ["worker", "lease"]
