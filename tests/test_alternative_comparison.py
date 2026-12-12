"""Guard the common oracle against collapsing declarations or hiding false links."""

import json

import pytest

from benchmarks.alternatives_corpus import corpus
from benchmarks.compare_alternatives import python_gold, read_graph, score


def test_python_oracle_keeps_overloads_and_reports_api_identity_separately():
    source = "from typing import overload\n@overload\ndef handle(x: int) -> int: ...\n@overload\ndef handle(x: str) -> str: ...\ndef handle(x):\n    return x\n"
    gold = python_gold({"api.py": source})
    assert len(gold) == len({s["id"] for s in gold}) == 3
    assert len({s["logical_id"] for s in gold}) == 1
    case = {"symbols": gold, "files": {"api.py": source}, "edges": [], "closed_call_universe": False}
    graph = {"nodes": [{"id": "implementation", "name": "handle", "path": "api.py", "line": 6, "kind": "function"}], "edges": []}
    measured = score(graph, case)
    assert measured["symbol_covered"] == 1
    assert measured["symbol_total"] == 3
    assert measured["logical_symbols_covered"] == measured["logical_symbols_total"] == 1


def test_scorer_rejects_duplicate_oracle_ids():
    symbol = {"id": "same", "path": "a.py", "name": "f", "line": 1}
    with pytest.raises(ValueError, match="unique"):
        score({"nodes": [], "edges": []}, {"symbols": [symbol, symbol]})


def test_closed_call_universe_counts_false_edges_not_just_more_edges():
    case = corpus()
    for s in case["symbols"]:
        s["kind"] = "class" if s["name"].endswith(("Base", "Child", "Bench")) else "function"
    nodes = [{**s, "id": s["id"], "kind": s["kind"]} for s in case["symbols"]]
    graph = {"nodes": nodes, "edges": [*case["edges"],
             {"source": "python/basic.py::py_root", "target": "python/basic.py::py_unused", "kind": "calls"}]}
    result = score(graph, case)
    assert result["symbol_covered"] == result["symbol_total"]
    assert result["calls"] == {"true_positive": 19, "false_negative": 0, "false_positive": 1}


def test_graphify_labels_and_source_lines_are_normalized_without_case_folding(tmp_path):
    output = tmp_path / "output/graphify-out"
    output.mkdir(parents=True)
    (output / "graph.json").write_text(json.dumps({"nodes": [
        {"id": "method", "label": ".perform()", "source_file": "src/a.py", "source_location": "L7"},
        {"id": "class", "label": "Session", "source_file": "src/a.py", "source_location": "L9"},
    ], "edges": []}))
    graph = read_graph("graphify", tmp_path / "source", output.parent)
    assert [(n["name"], n["line"]) for n in graph["nodes"]] == [("perform", 7), ("Session", 9)]


def test_line_and_path_identity_prevent_matching_the_wrong_definition():
    gold = python_gold({"first.py": "def run(): pass\n", "second.py": "\ndef run(): pass\n"})
    case = {"symbols": gold, "files": {"first.py": "", "second.py": ""}, "edges": [], "closed_call_universe": False}
    graph = {"nodes": [{"id": "wrong-location", "path": "first.py", "name": "run", "line": 2, "kind": "function"}], "edges": []}
    assert score(graph, case)["symbol_covered"] == 0
