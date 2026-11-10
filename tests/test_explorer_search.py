"""The browser explorer exposes the same source retrieval as CLI/MCP search."""

import json
from urllib.parse import urlencode

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.serve import _query_param, _query_usize, _search_json
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("query", ["café", "検索", "🔍 key", "C++", "a/b?x=1&y=2", "a+b c"])
def test_browser_search_query_round_trips_utf8_and_reserved_characters(query):
    request = "/api/search?" + urlencode({"q": query})
    assert _query_param(request, "q") == query


def test_query_parameters_preserve_first_value_and_empty_values():
    assert _query_param("/api/search?q=&q=second", "q") == ""
    assert _query_param("/api/search?q=first&q=second", "q") == "first"
    assert _query_param("/api/search?limit=10", "q") is None
    assert _query_param("/api/search?q=bad%ZZ", "q") == "bad%ZZ"


@pytest.mark.parametrize("value, expected", [("-3", 0), ("bad", 0), ("0", 0), ("12", 12)])
def test_pagination_parameters_are_nonnegative(value, expected):
    assert _query_usize("/api/search?offset=" + value, "offset") == expected


def test_explorer_finds_behavior_and_keeps_browser_hit_fields(tmp_path):
    graph = Graph()
    wanted = graph.add_node(
        Node.new(NodeKind.FUNCTION, "file::app.py::perform")
        .with_source("app.py", 1, 3)
        .with_source_text("def perform():\n    validatePaymentCredentials()"))
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    response = json.loads(_search_json(str(database), "validatePaymentCredentials", "/api/search?limit=1"))
    hit = response["hits"][0]
    assert hit["id"] == wanted.value
    assert hit["label"] == "perform"
    assert hit["qname"] == "file::app.py::perform"
    assert hit["kind"] == "function"
    assert "source_match" in hit["signals"]
    assert set(hit) == {"id", "score", "label", "qname", "kind", "signals"}


def test_explorer_source_search_respects_page_offset(tmp_path):
    graph = Graph()
    for name in ("first", "second"):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"file::app.py::{name}")
                       .with_source("app.py", 1, 3)
                       .with_source_text(f"def {name}():\n    validatePaymentCredentials()"))
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    first = json.loads(_search_json(str(database), "validating payment credentials",
                                   "/api/search?limit=1"))
    second = json.loads(_search_json(str(database), "validating payment credentials",
                                    "/api/search?limit=1&offset=1"))
    assert len(first["hits"]) == len(second["hits"]) == 1
    assert first["hits"][0]["id"] != second["hits"][0]["id"]
    assert first["guardrails"]["hits"]["has_more"] is True
    assert first["guardrails"]["hits"]["total_is_exact"] is False
    assert second["guardrails"]["hits"]["has_more"] is False
    assert second["guardrails"]["hits"]["total_is_exact"] is True
    assert second["guardrails"]["hits"]["offset"] == 1
