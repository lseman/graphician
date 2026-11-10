"""Subdivision follows graph connections and preserves original identities."""

from __future__ import annotations

import pytest

from graphician.analysis.communities import split as module
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.architecture import community_split_json


def add_group(graph, prefix, count):
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{prefix}{i}")
                         .with_source("app.py", 1, 2)) for i in range(count)]
    for source in ids:
        for target in ids:
            if source != target:
                graph.add_edge(source, target, Edge.extracted(EdgeKind.CALLS))
    return ids


def test_dense_group_is_retained_when_no_valid_subdivision_exists():
    graph = Graph()
    add_group(graph, "dense", 12)
    result = community_split_json(graph, threshold=0.25, min_size=3)
    assert result["algorithm"] == "leiden"
    assert result["original_count"] == result["final_count"] == 1
    assert result["new_communities"] == 0
    assert result["communities"][0]["size"] == 12
    assert result["unsplit_communities"][0]["reason"] == "no_valid_subdivision"


def test_same_file_groups_follow_connections_instead_of_insertion_order():
    graph = Graph()
    for group in ("a", "b", "c", "d"):
        add_group(graph, group, 3)
    result = module.split_oversized(graph, threshold_pct=0.25, min_size=3)
    assert result["original_count"] == result["final_count"] == 4
    assert all(community["size"] == 3 for community in result["communities"])
    assert {name for group in result["communities"] for name in group["nodes"]} == {
        node.qualified_name for _, node in graph.nodes()
    }


def test_subdivision_maps_temporary_ids_back_to_noncontiguous_originals(monkeypatch):
    graph = Graph()
    removed = add_group(graph, "removed", 5)
    for nid in removed:
        graph.remove_node(nid)
    left = add_group(graph, "left", 4)
    right = add_group(graph, "right", 4)
    original = module.leiden_with_options
    calls = 0

    def detect(current, options):
        nonlocal calls
        calls += 1
        # Exercise refinement of an initially coarse partition. Subsequent
        # subdivision uses the real Leiden implementation on actual edges.
        if calls == 1:
            return {nid: 0 for nid, _ in current.nodes()}
        return original(current, options)

    monkeypatch.setattr(module, "leiden_with_options", detect)
    result = module.split_oversized(graph, threshold_pct=0.5, min_size=3)
    assert result["split_count"] == 1
    assert result["final_count"] == 2
    assert {frozenset(group["node_ids"]) for group in result["communities"]} == {
        frozenset(nid.value for nid in left), frozenset(nid.value for nid in right),
    }
    assert sum(group["size"] for group in result["communities"]) == graph.node_count()


@pytest.mark.parametrize("threshold,min_size", [(0, 3), (1.1, 3), (float("nan"), 3), (0.5, 0)])
def test_invalid_split_options_are_rejected(threshold, min_size):
    with pytest.raises(ValueError):
        module.split_oversized(Graph(), threshold, min_size)
