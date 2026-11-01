"""Architecture follows code structure; compiler proofs refresh cached analysis."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from graphician._extract import HAS_RUST
from graphician.analysis.architecture import architecture_graph
from graphician.analysis.communities import louvain
from graphician.analysis.native import native_graph
from graphician.core import Confidence, Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction.compiler import (
    CompilerEdgeEvidence,
    CompilerEvidenceFile,
    apply_compiler_evidence,
    load_compiler_evidence,
)
from graphician.interfaces.cli.response.architecture import architecture_overview_json
from graphician.persistence.store import GraphStore


def definition(graph, name):
    return graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}").with_source("app.py", 1, 3))


def fixture_graph():
    graph = Graph()
    ids = [definition(graph, name) for name in ("a", "b", "c", "d")]
    graph.add_edge(ids[0], ids[1], Edge.inferred(EdgeKind.CALLS, 0.4))
    graph.add_edge(ids[2], ids[3], Edge.extracted(EdgeKind.CALLS))
    variable = graph.add_node(Node.new(NodeKind.VARIABLE, "var::app::value").with_source("app.py", 1, 3))
    stub = graph.add_node(Node.new(NodeKind.CLASS, "stub::list"))
    for nid in ids:
        graph.add_edge(nid, variable, Edge.extracted(EdgeKind.DATA_FLOW))
        graph.add_edge(nid, stub, Edge.extracted(EdgeKind.CALLS))
    return graph, ids


def test_architecture_uses_graph_communities_and_excludes_noise():
    graph, ids = fixture_graph()
    graph.remove_edge_by_kind(ids[0], ids[1], EdgeKind.CALLS)
    graph.add_edge(ids[0], ids[1], Edge.extracted(EdgeKind.CALLS))
    response = architecture_overview_json(graph)
    assert response["projection"] == "code"
    assert response["community_algorithm"] == "louvain"
    assert response["node_count"] == 4
    assert response["edge_count"] == 2
    # All definitions share app.py; file grouping would find one community.
    assert response["community_count"] == 2
    assert response["original_node_count"] == 6
    raw = architecture_overview_json(graph, include_synthetic=True)
    assert raw["projection"] == "full"
    assert raw["node_count"] == 6
    assert graph.node_count() == 6


def test_projection_cache_tracks_graph_edits_without_sharing_mutable_data():
    graph, ids = fixture_graph()
    projected = architecture_graph(graph)
    assert architecture_graph(graph) is projected
    projected.node(projected.find_by_qname("app::a")).properties["mutated"] = True
    assert "mutated" not in graph.node(ids[0]).properties
    definition(graph, "new")
    refreshed = architecture_graph(graph)
    assert refreshed is not projected
    assert refreshed.find_by_qname("app::new") is not None


@pytest.mark.skipif(not HAS_RUST, reason="native extension unavailable")
def test_community_detection_retains_native_snapshot_between_queries():
    graph, _ = fixture_graph()
    assert graph._native_snapshot is None
    first = louvain(graph)
    snapshot = graph._native_snapshot
    assert snapshot is not None
    assert louvain(graph) == first
    assert graph._native_snapshot is snapshot


def test_compiler_evidence_preserves_proofs_and_invalidates_confidence_cache():
    graph, ids = fixture_graph()
    projection = architecture_graph(graph)
    snapshot = native_graph(graph)
    evidence = CompilerEvidenceFile(1, "language-server", (
        CompilerEdgeEvidence("app::a", "app::b", EdgeKind.CALLS, "definition lookup"),
        CompilerEdgeEvidence("app::missing", "app::a", EdgeKind.CALLS),
    ))
    report = apply_compiler_evidence(graph, evidence)
    assert report.upgraded == 1
    assert report.unresolved == 1
    assert architecture_graph(graph) is not projection
    if HAS_RUST:
        assert native_graph(graph) is not snapshot
    edge = next(edge for target, edge in graph.out_neighbors(ids[0]) if target == ids[1])
    assert edge.confidence == Confidence.EXTRACTED
    assert edge.properties["score"] == 1.0
    revision = graph._native_revision
    assert apply_compiler_evidence(graph, evidence).upgraded == 0
    assert graph._native_revision == revision
    apply_compiler_evidence(graph, CompilerEvidenceFile(1, "compiler", (
        CompilerEdgeEvidence("app::a", "app::b", EdgeKind.CALLS),
    )))
    assert edge.properties["compiler_evidence"] == [
        {"provider": "language-server", "detail": "definition lookup"},
        {"provider": "compiler"},
    ]
    assert "evidence_detail" not in edge.properties


def test_evidence_additions_and_parallel_edges_do_not_repeat_graph_scans(monkeypatch):
    graph, ids = fixture_graph()
    graph.add_edge(ids[0], ids[1], Edge.ambiguous(EdgeKind.CALLS))
    original = graph.edges
    scans = []

    def counted():
        scans.append(1)
        return original()

    monkeypatch.setattr(graph, "edges", counted)
    evidence = CompilerEvidenceFile(1, "compiler", (
        CompilerEdgeEvidence("app::a", "app::b", EdgeKind.CALLS),
        CompilerEdgeEvidence("app::b", "app::c", EdgeKind.CALLS),
        CompilerEdgeEvidence("app::b", "app::c", EdgeKind.CALLS),
    ))
    report = apply_compiler_evidence(graph, evidence)
    assert report.added == 1
    assert report.upgraded == 2
    assert len(scans) == 1
    assert all(edge.confidence == Confidence.EXTRACTED
               for target, edge in graph.out_neighbors(ids[0]) if target == ids[1])
    assert sum(target == ids[2] for target, _ in graph.out_neighbors(ids[1])) == 1


@pytest.mark.parametrize("payload", [
    {"version": True, "provider": "compiler"},
    {"version": 1, "provider": "compiler", "edges": [
        {"source": "", "target": "app::a", "kind": "calls"},
    ]},
])
def test_compiler_evidence_rejects_malformed_identifiers_and_versions(tmp_path, payload):
    path = tmp_path / "evidence.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        load_compiler_evidence(path)


def test_architecture_cli_exposes_filtered_and_full_views(tmp_path):
    graph, _ = fixture_graph()
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        path = str(store.db_path)
    command = [sys.executable, "-m", "graphician", "--db", path, "architecture"]
    filtered = json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)
    raw = json.loads(subprocess.run([*command, "--include-synthetic"], check=True,
                                    capture_output=True, text=True).stdout)
    assert filtered["node_count"] == 4
    assert raw["node_count"] == 6
    assert all(not item["qualified_name"].startswith("stub::") for item in filtered["top_hubs"])
