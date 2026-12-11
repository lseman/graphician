"""Question resolution keeps search ambiguity and bounded traversal explicit."""

import json

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _minimal_context, tool_response
from graphician.interfaces.transport.jsonl_worker import _handle_query
from graphician.persistence.store import GraphStore


def fixture_graph():
    graph = Graph()
    roots = []
    for path in ("keys.py", "vault.py"):
        roots.append(graph.add_node(
            Node.new(NodeKind.FUNCTION, f"file::{path}::perform")
            .with_source(path, 1, 3)
            .with_source_text('def perform():\n    """Rotate encryption keys."""\n    save()\n')))
    unrelated = graph.add_node(Node.new(NodeKind.FUNCTION, "file::unrelated.py::noise")
                               .with_source("unrelated.py", 1, 2))
    unresolved = graph.add_node(Node.new(NodeKind.FUNCTION, "call::save"))
    for node_id in [*roots, unrelated]:
        graph.add_edge(node_id, unresolved, Edge.ambiguous(EdgeKind.CALLS))
    return graph, roots


def assert_budget(result, budget):
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= budget
    names = {node["qualified_name"] for node in result["nodes"]}
    assert all(edge["source"] in names and edge["target"] in names for edge in result["edges"])


def test_question_uses_multiple_source_roots_before_their_neighborhoods():
    graph, roots = fixture_graph()
    result = _minimal_context(graph, {"target": "where are encryption keys rotated",
                                      "include_source": True, "token_budget": 2000})
    assert result["resolution_method"] == "ranked_search"
    assert result["query"] == "where are encryption keys rotated"
    assert {seed["id"] for seed in result["resolved_seeds"]} == {root.value for root in roots}
    assert all("source_match" in seed["reasons"] for seed in result["resolved_seeds"])
    assert [node["depth"] for node in result["nodes"]] == [0, 0, 1]
    assert "file::unrelated.py::noise" not in {node["qualified_name"] for node in result["nodes"]}
    assert all("source_text" in node for node in result["nodes"][:2])
    assert_budget(result, 2000)


@pytest.mark.parametrize("budget,limit", [(0, 50), (100, 50), (1000, 1), (1000, 2)])
def test_question_obeys_shared_node_and_token_budgets(budget, limit):
    graph, _ = fixture_graph()
    result = _minimal_context(graph, {"target": "rotate encryption keys", "limit": limit,
                                      "include_source": True, "token_budget": budget})
    assert len(result["nodes"]) <= limit
    assert result["truncated"]
    assert_budget(result, budget)


def test_ambiguous_names_are_reported_as_candidates_and_exact_names_stay_exact():
    graph, roots = fixture_graph()
    result = _minimal_context(graph, {"target": "perform", "max_hops": 0})
    assert len(result["resolved_seeds"]) == 2
    exact = _minimal_context(graph, {"target": "file::keys.py::perform", "max_hops": 0})
    assert "resolution_method" not in exact
    assert [node["qualified_name"] for node in exact["nodes"]] == ["file::keys.py::perform"]
    numeric = _minimal_context(graph, {"target": str(roots[0].value), "max_hops": 0})
    assert numeric == exact
    for missing in ("file::missing.py::perform", "999999", "+999999", "-999999", "zz_unmatched_9741"):
        assert "error" in _minimal_context(graph, {"target": missing})


def test_seed_limit_and_edge_filters_apply_to_questions():
    graph, _ = fixture_graph()
    result = _minimal_context(graph, {"target": "rotate encryption keys", "seed_limit": 1,
                                      "edge_kinds": []})
    assert len(result["resolved_seeds"]) == len(result["nodes"]) == 1
    assert result["edges"] == []


def test_cli_and_worker_questions_share_the_persisted_search_path(tmp_path):
    graph, _ = fixture_graph()
    database = str(tmp_path / "graphician.db")
    with GraphStore(database) as store:
        store.save_graph(graph)
    params = {"target": "where are encryption keys rotated", "include_source": True,
              "no_hints": True}
    cli = tool_response(database, "minimal_context", params)
    worker = _handle_query({"id": "question", "db": database,
                            "operation": "minimal_context", "params": params})
    assert worker["ok"]
    assert cli == worker["result"]
    assert cli["nodes"]
    assert_budget(cli, 4000)
