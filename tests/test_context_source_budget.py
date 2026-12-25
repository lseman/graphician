"""Opt-in context source shares the record budget and discloses truncation."""

import json

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import _minimal_context


@pytest.mark.parametrize("text", ["def run():\n    work()\n", "é😀\\\"\n" * 1000, ""])
@pytest.mark.parametrize("budget", [0, 100, 500, 4000])
def test_source_context_stays_within_record_budget(text, budget):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::main::run").with_source_text(text))
    result = _minimal_context(graph, {"target": "file::main::run", "include_source": True,
                                     "source_char_limit": 10000, "token_budget": budget})
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= budget
    assert result["source_scope"] == "stored_snippets"
    for node in result["nodes"]:
        if "source_text" in node:
            assert text.startswith(node["source_text"])
            assert node["source_truncated"] is (node["source_text"] != text)


def test_source_context_is_opt_in_and_char_limited():
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "run").with_source_text("abcdef"))
    assert "source_text" not in _minimal_context(graph, {"target": "run"})["nodes"][0]
    result = _minimal_context(graph, {"target": "run", "include_source": True, "source_char_limit": 3})
    assert result["nodes"][0]["source_text"] == "abc"
    assert result["nodes"][0]["source_truncated"] is True
    assert "source_char_limit" in result["truncation_reasons"]


def test_source_context_returns_complete_short_snippet():
    graph = Graph()
    text = "def run():\n    work()\n"
    graph.add_node(Node.new(NodeKind.FUNCTION, "run").with_source_text(text))
    result = _minimal_context(graph, {"target": "run", "include_source": True})
    assert result["nodes"][0]["source_text"] == text
    assert result["nodes"][0]["source_truncated"] is False
    assert not result["truncated"]


def test_metadata_survives_when_snippet_fields_cannot_fit():
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "run").with_source_text("long source"))
    metadata = _minimal_context(graph, {"target": "run"})
    result = _minimal_context(graph, {"target": "run", "include_source": True,
                                     "token_budget": metadata["used_tokens"]})
    assert result["nodes"] == metadata["nodes"]
    assert result["source_omitted_for_budget"] == 1
    assert result["truncation_reasons"] == ["source_budget"]


@pytest.mark.parametrize("text", ["a" * 125, "é😀\\\"\n" * 6])
def test_source_returns_longest_prefix_that_fits(text):
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "run").with_source_text(text))
    params = {"target": "run", "include_source": True}
    full = _minimal_context(graph, params)["nodes"][0]
    sizes = [
        len(json.dumps({**full, "source_text": text[:i], "source_truncated": i < len(text)}))
        for i in range(len(text) + 1)
    ]
    for budget in range((sizes[0] + 3) // 4, (sizes[-1] + 3) // 4 + 1):
        result = _minimal_context(graph, {**params, "token_budget": budget})
        longest = max(i for i, size in enumerate(sizes) if size <= budget * 4)
        assert result["nodes"][0]["source_text"] == text[:longest]
        assert result["used_tokens"] == (sizes[longest] + 3) // 4
