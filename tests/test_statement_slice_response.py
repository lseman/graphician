"""Experimental statement queries must enforce semantic and response boundaries."""

import json

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response
from graphician.interfaces.cli.response.statement_slice import handle_statement_slice
from graphician.persistence.store import GraphStore

SOURCE = "def work(first, second):\n    value = first\n    value = second\n    return value\n"


def graph_for(source=SOURCE, end_line=None):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work")
                   .with_source("app.py", 1, end_line or len(source.splitlines()))
                   .with_source_text(source))
    return graph


def test_statement_query_excludes_overwritten_definition_and_keeps_return_first():
    result = handle_statement_slice(graph_for(), {"target": "file::app.py::work"})
    assert result["experimental"] is True
    assert result["nodes"][0]["kind"] == "return"
    assert result["returned_parameter_names"] == ["second"]
    assert {node["line_start"] for node in result["nodes"] if node["kind"] != "parameter"} == {3, 4}
    assert result["truncated"] is False


@pytest.mark.parametrize("budget", [0, 100, 1000, 32000])
def test_statement_record_budget_and_edge_endpoints(budget):
    result = handle_statement_slice(graph_for(), {"target": "work", "token_budget": budget})
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= budget
    ids = {node["id"] for node in result["nodes"]}
    assert all(edge["source"] in ids and edge["target"] in ids for edge in result["edges"])


def test_statement_line_criterion_is_prioritized_and_snippet_relative():
    result = handle_statement_slice(graph_for(), {"target": "work", "criterion_line": 2})
    assert result["criterion"] == "statement_line"
    assert result["criterion_line"] == 2
    assert result["nodes"][0]["id"] in result["criterion_node_ids"]
    assert result["nodes"][0]["line_start"] == 2
    assert result["returned_parameter_names"] == ["first"]
    assert all(record["kind"] != "return" for record in result["nodes"])


def test_invalid_statement_line_is_an_explicit_tool_error():
    result = handle_statement_slice(graph_for(), {"target": "work", "criterion_line": 99})
    assert result["analysis_status"] == "unavailable"
    assert "criterion_line" in result["error"]
    assert "nodes" not in result


@pytest.mark.parametrize("budget", [0, 100, 1000])
def test_forward_statement_slice_orders_consumers_and_respects_record_budget(budget):
    result = handle_statement_slice(graph_for(), {
        "target": "work", "criterion_line": 3, "direction": "forward", "token_budget": budget,
    })
    assert result["direction"] == "forward"
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= budget
    if budget == 1000:
        assert [node["line_start"] for node in result["nodes"]] == [3, 4]
        assert result["returned_parameter_names"] == []


def test_forward_statement_query_without_criterion_returns_error():
    result = handle_statement_slice(graph_for(), {"target": "work", "direction": "forward"})
    assert result["analysis_status"] == "unavailable"
    assert "criterion_line" in result["error"]


def test_parameter_criterion_is_exposed_and_prioritized_in_tool_response():
    result = handle_statement_slice(graph_for(), {
        "target": "work", "criterion_parameter": "second", "direction": "forward",
    })
    assert result["criterion"] == "parameter"
    assert result["criterion_parameter"] == "second"
    assert result["nodes"][0]["kind"] == "parameter"
    assert [node["line_start"] for node in result["nodes"]] == [1, 3, 4]


def test_expression_consumers_still_require_partial_opt_in():
    graph = graph_for("def work(value):\n    send(value)\n")
    params = {"target": "work", "criterion_parameter": "value", "direction": "forward"}
    assert "error" in handle_statement_slice(graph, params)
    allowed = handle_statement_slice(graph, {**params, "allow_partial": True})
    assert allowed["analysis_status"] == "partial"
    assert [node["kind"] for node in allowed["nodes"]] == ["parameter", "expression_use"]


def test_column_criterion_is_exposed_with_utf8_source_spans():
    source = "def work(first, second):\n    café = first; chosen = second\n    return chosen\n"
    column = len("    café = first; ".encode())
    result = handle_statement_slice(graph_for(source), {
        "target": "work", "criterion_line": 2, "criterion_column": column,
    })
    assert result["criterion_column"] == column
    assert result["returned_parameter_names"] == ["second"]
    assert result["nodes"][0]["column_start"] == column
    assert result["column_unit"] == "utf8_bytes"


@pytest.mark.parametrize("statement,kind", [("raise ValueError(value)", "raise_use"),
                                           ("assert value", "assertion_use")])
def test_error_path_sites_require_partial_opt_in(statement, kind):
    graph = graph_for(f"def work(value):\n    {statement}\n")
    params = {"target": "work", "criterion_line": 2}
    assert "error" in handle_statement_slice(graph, params)
    result = handle_statement_slice(graph, {**params, "allow_partial": True})
    assert result["nodes"][0]["kind"] == kind
    assert result["returned_parameter_names"] == ["value"]
    assert result["analysis_status"] == "partial"


@pytest.mark.parametrize("source,status,syntactic,analyzed", [
    ("def work():\n    pass\n", "no_explicit_returns", 0, 0),
    ("def work(value):\n    return value\n", "matched", 1, 1),
    ("def work(value):\n    try:\n        return value\n    finally:\n        pass\n", "matched", 1, 1),
    ("def work(value):\n    raise ValueError()\n    return value\n", "no_analyzed_return_sites", 1, 0),
    ("def work():\n    def nested():\n        return 1\n", "no_explicit_returns", 0, 0),
])
def test_empty_return_criteria_explain_scope_and_analysis_status(source, status, syntactic, analyzed):
    result = handle_statement_slice(graph_for(source), {"target": "work", "allow_partial": True})
    assert result["criterion_status"] == status
    assert result["syntactic_return_count"] == syntactic
    assert result["analyzed_return_count"] == analyzed


def test_zero_record_budget_does_not_report_matched_criterion_as_absent():
    result = handle_statement_slice(graph_for(), {"target": "work", "token_budget": 0})
    assert result["nodes"] == []
    assert result["criterion_status"] == "matched"
    assert result["truncated"] is True


def test_match_return_is_available_only_with_explicit_partial_opt_in():
    source = "def work(value):\n    match value:\n        case captured:\n            return captured\n"
    graph = graph_for(source)
    assert "error" in handle_statement_slice(graph, {"target": "work"})
    result = handle_statement_slice(graph, {"target": "work", "allow_partial": True})
    assert result["returned_parameter_names"] == ["value"]
    assert result["criterion_status"] == "matched"
    assert result["analysis_status"] == "partial"
    assert "Match" in result["unsupported"]


def test_literal_unpacking_response_keeps_only_selected_binding_origin():
    source = "def work(first, second):\n    left, right = first, second\n    return right\n"
    result = handle_statement_slice(graph_for(source), {"target": "work"})
    assert result["returned_parameter_names"] == ["second"]
    binding = next(node for node in result["nodes"] if node["kind"] == "assignment")
    assert binding["defines"] == ["right"]
    assert binding["source_text"] == "left, right = first, second"


def test_condition_capture_is_supported_but_comprehension_capture_is_rejected():
    whole = graph_for("def work(value):\n    if (captured := value):\n        pass\n    return captured\n")
    result = handle_statement_slice(whole, {"target": "work"})
    assert result["analysis_status"] == "supported_subset"
    assert result["returned_parameter_names"] == ["value"]
    embedded = graph_for("def work(value, flag):\n    if [(captured := value) for item in flag]:\n        pass\n    return captured\n")
    rejected = handle_statement_slice(embedded, {"target": "work"})
    assert "error" in rejected
    assert "assignment_expression_flow" in rejected["unsupported"]


def test_partial_statement_analysis_requires_explicit_request():
    graph = graph_for("def work(value):\n    try:\n        value = 42\n    except Exception:\n        pass\n    return value\n")
    rejected = handle_statement_slice(graph, {"target": "work"})
    assert rejected["analysis_status"] == "partial"
    assert "Try" in rejected["unsupported"]
    assert "error" in rejected and "nodes" not in rejected
    allowed = handle_statement_slice(graph, {"target": "work", "allow_partial": True})
    assert allowed["analysis_status"] == "partial"
    assert allowed["nodes"]


@pytest.mark.parametrize("budget", [{"max_analysis_nodes": 1}, {"max_analysis_steps": 1}])
def test_statement_analysis_budget_failures_are_not_successful_slices(budget):
    result = handle_statement_slice(graph_for(), {"target": "work", **budget})
    assert result["analysis_status"] == "budget_exhausted"
    assert "error" in result and "nodes" not in result


def test_valid_prefix_shorter_than_stored_function_range_is_rejected():
    result = handle_statement_slice(graph_for(end_line=20), {"target": "work"})
    assert result["analysis_status"] == "source_incomplete_or_capped"
    assert "nodes" not in result


def test_near_cap_source_is_rejected_even_before_parser_can_accept_a_prefix():
    source = "def work():\n    #" + "x" * 12000 + "\n    return 1\n"
    result = handle_statement_slice(graph_for(source), {"target": "work"})
    assert result["analysis_status"] == "source_incomplete_or_capped"


def test_statement_source_can_be_omitted_to_prioritize_metadata():
    result = handle_statement_slice(graph_for(), {"target": "work", "include_source": False})
    assert all("source_text" not in node for node in result["nodes"])
    assert result["returned_parameter_names"] == ["second"]


def test_public_dispatch_keeps_budgeted_roots_and_valid_edges_with_offset(tmp_path):
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph_for())
    result = tool_response(str(database), "statement_slice", {
        "target": "work", "offset": 1, "response_limit": 2, "include_source": False,
    })
    assert len(result["nodes"]) == 2
    assert result["nodes"][0]["kind"] == "return"
    assert result["truncated"] is True
    ids = {node["id"] for node in result["nodes"]}
    assert all(edge["source"] in ids and edge["target"] in ids for edge in result["edges"])
