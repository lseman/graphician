"""Ablation controls preserve candidate scope and file-retrieval measurements."""

from evaluate.experiment_graph_reranking import preserve_file_slots, rerank
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind


def fixture():
    graph = Graph()
    hits = []
    for index in range(6):
        uri = f"{index % 2}.py"
        nid = graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{uri}::f{index}").with_source(uri, 1, 2))
        hits.append({"id": nid.value, "source_uri": uri, "kind": "function", "score": 1.5})
    return graph, hits


def test_within_file_control_preserves_every_file_slot_and_candidate():
    _, hits = fixture()
    ranked = preserve_file_slots(hits, list(reversed(hits)))
    assert [hit["source_uri"] for hit in ranked] == [hit["source_uri"] for hit in hits]
    assert {hit["id"] for hit in ranked} == {hit["id"] for hit in hits}
    assert [hit["id"] for hit in ranked] == [4, 5, 2, 3, 0, 1]


def test_zero_weight_is_an_exact_control():
    graph, hits = fixture()
    assert rerank(graph, hits, 0) is hits


def test_ambiguous_and_noncall_edges_do_not_enter_diffusion():
    graph, hits = fixture()
    baseline = rerank(graph, hits, 0.15)
    ids = [node_id for node_id, _ in graph.nodes()]
    graph.add_edge(ids[0], ids[5], Edge.ambiguous(EdgeKind.CALLS))
    graph.add_edge(ids[0], ids[4], Edge.extracted(EdgeKind.DEFINES))
    assert rerank(graph, hits, 0.15) == baseline
