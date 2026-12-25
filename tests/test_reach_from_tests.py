"""Test coverage follows calls from tests, keeping direct and indirect apart."""
from __future__ import annotations

from graphician.analysis.changes import compute_risk, compute_test_coverage
from graphician.analysis.communities.gaps import knowledge_gaps
from graphician.analysis.coverage import graph_coverage
from graphician.analysis.reach_from_tests import (
    MAX_TEST_DISTANCE,
    distances_from_tests,
    nearest_tests,
)
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.flows import handle_test_coverage


def _chain(length: int) -> tuple[Graph, list]:
    """A test that calls f1, which calls f2, and so on."""
    graph = Graph()
    test = graph.add_node(Node.new(NodeKind.FUNCTION, "tests::test_it").with_property("is_test", True))
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, f"app::f{i}").with_source("app.py", i, i))
           for i in range(1, length + 1)]
    for source, target in zip([test, *ids], ids, strict=False):
        graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    return graph, ids


def test_distance_counts_calls_and_stops_at_the_limit() -> None:
    graph, ids = _chain(MAX_TEST_DISTANCE + 2)
    distances = distances_from_tests(graph)
    assert [distances.get(i.value) for i in ids] == [1, 2, 3, 4, 5, None, None]
    assert nearest_tests(graph, ids[2])[0][1] == 3
    assert nearest_tests(graph, ids[-1]) == []


def test_distances_follow_graph_edits() -> None:
    graph, ids = _chain(2)
    extra = graph.add_node(Node.new(NodeKind.FUNCTION, "app::extra"))
    assert extra.value not in distances_from_tests(graph)
    graph.add_edge(ids[1], extra, Edge.extracted(EdgeKind.CALLS))
    assert distances_from_tests(graph)[extra.value] == 3


def test_recursion_terminates_and_constructors_are_reached() -> None:
    graph, ids = _chain(2)
    graph.add_edge(ids[1], ids[0], Edge.extracted(EdgeKind.CALLS))
    owner = graph.add_node(Node.new(NodeKind.CLASS, "app::Thing"))
    constructor = graph.add_node(Node.new(NodeKind.METHOD, "app::Thing::__init__"))
    graph.add_edge(ids[0], owner, Edge.extracted(EdgeKind.CALLS))
    distances = distances_from_tests(graph)
    assert distances[ids[0].value] == 1
    assert distances[constructor.value] == distances[owner.value] == 2
    assert nearest_tests(graph, constructor)[0][1] == 2


def test_library_stand_ins_are_not_project_functions() -> None:
    graph, _ids = _chain(1)
    test = graph.find_by_qname("tests::test_it")
    for name in ("stub::import::json::dumps", "call::unknown"):
        stub = graph.add_node(Node.new(NodeKind.FUNCTION, name))
        graph.add_edge(test, stub, Edge.extracted(EdgeKind.CALLS))
    assert graph_coverage(graph)["test_links"]["total"] == 1
    result = compute_test_coverage(graph)
    assert (result["tested_count"], result["untested_count"]) == (1, 0)


def test_reports_separate_direct_from_indirect() -> None:
    graph, _ids = _chain(MAX_TEST_DISTANCE + 1)
    result = compute_test_coverage(graph)
    assert (result["directly_tested_count"], result["indirectly_tested_count"], result["untested_count"]) == (1, 4, 1)
    scores = {row["qualified_name"]: next(f["score"] for f in row["factors"] if f["name"] == "test_coverage")
              for row in compute_risk(graph)["risk_scores"]}
    assert scores["app::f1"] < scores["app::f2"] < scores["app::f6"]
    entry = handle_test_coverage(graph, "unused.db", {"target": "app::f3"})["result"]["covered"][0]
    assert entry["tests"] == []
    assert entry["indirect_tests"][0]["distance"] == 3


def test_knowledge_gaps_skip_reached_symbols_and_stand_ins() -> None:
    graph, ids = _chain(2)
    stub = graph.add_node(Node.new(NodeKind.FUNCTION, "stub::import::json::dumps"))
    lonely = graph.add_node(Node.new(NodeKind.FUNCTION, "app::lonely"))
    busiest = graph.add_node(Node.new(NodeKind.CLASS, "app::Busiest"))
    file = graph.add_node(Node.new(NodeKind.FILE, "file::app.py"))
    graph.add_edge(file, busiest, Edge.extracted(EdgeKind.DEFINES))
    for index in range(6):
        caller = graph.add_node(Node.new(NodeKind.FUNCTION, f"app::caller_{index}"))
        for target in (ids[1], stub, lonely, busiest):
            graph.add_edge(caller, target, Edge.extracted(EdgeKind.CALLS))
        importer = graph.add_node(Node.new(NodeKind.FILE, f"file::importer_{index}.py"))
        graph.add_edge(importer, file, Edge.extracted(EdgeKind.IMPORTS))
    hotspots = [item["qualified_name"] for item in knowledge_gaps(graph)["untested_hotspots"]]
    assert hotspots == ["app::Busiest", "app::lonely"]
