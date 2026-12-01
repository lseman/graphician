"""Flows and data flow are computed on query; bulk graph operations stay exact."""

import gc
import json

from graphician.core.edge import Edge, EdgeKind
from graphician.core.gc_pause import gc_paused
from graphician.core.graph import Graph
from graphician.core.node import Node, NodeKind
from graphician.extraction.flows import compute_flows, flow_index
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.on_demand import data_flow_graph
from graphician.extraction.parallel import MIN_FILES
from graphician.extraction.patterns.framework_patterns import PatternMatch
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli.response import tool_response
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload

SOURCE = """\
def leaf(value):
    result = value
    return result


def middle(value):
    return leaf(value)


def main():
    return middle(1)
"""


def _build(tmp_path):
    (tmp_path / "app.py").write_text(SOURCE)
    return ExtractionPipeline(LanguageRegistry()).build(tmp_path)


def _data_flow_edges(graph):
    return [edge for _, _, _, edge in graph.edges() if edge.kind is EdgeKind.DATA_FLOW]


def test_build_stores_no_flows_or_data_flow(tmp_path):
    graph = _build(tmp_path)

    assert not any(node.kind in (NodeKind.FLOW, NodeKind.VARIABLE) for _, node in graph.nodes())
    assert not _data_flow_edges(graph)


def test_flows_are_traced_on_query_and_follow_graph_changes(tmp_path):
    graph = _build(tmp_path)
    leaf = graph.find_by_qname("file::app.py::leaf")
    before = graph.node_count()

    (flow,) = flow_index(graph).through(leaf)

    assert flow.qualified_name == "flow::file::app.py::main"
    assert flow.properties["node_count"] == 3
    assert graph.node_count() == before
    assert flow_index(graph) is flow_index(graph)

    graph.remove_node(leaf)
    assert flow_index(graph).flows == []


def test_stored_flows_match_traced_flows(tmp_path):
    traced = flow_index(_build(tmp_path)).flows
    graph = _build(tmp_path)
    compute_flows(graph)

    stored = flow_index(graph).flows

    assert [flow.qualified_name for flow in stored] == [flow.qualified_name for flow in traced]
    assert [set(flow.members) for flow in stored] == [set(flow.members) for flow in traced]
    assert [flow.properties for flow in stored] == [flow.properties for flow in traced]


def test_data_flow_is_computed_without_changing_the_graph(tmp_path):
    graph = _build(tmp_path)
    owner = graph.find_by_qname("file::app.py::leaf")
    before = (graph.node_count(), graph.edge_count(), dict(graph.node(owner).properties))

    local = data_flow_graph(graph, owner)

    assert local is not None and _data_flow_edges(local)
    assert (graph.node_count(), graph.edge_count(), graph.node(owner).properties) == before


def test_data_flow_slice_tool_works_on_a_saved_graph(tmp_path):
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(_build(tmp_path))

    for params in (
        {"target": "return::file::app.py::leaf"},
        {"target": "file::app.py::leaf", "variable": "return_value"},
    ):
        result = tool_response(str(database), "data_flow_slice", {**params, "max_hops": 8})

        assert {node["name"] for node in result["nodes"]} == {"return_value", "result", "value"}


def _hub_graph():
    graph = Graph()
    ids = [graph.add_node(Node.new(NodeKind.FUNCTION, f"f{i}")) for i in range(6)]
    for src in ids:
        for dst in ids:
            graph.add_edge(src, dst, Edge.extracted(EdgeKind.CALLS))
    return graph, ids


def test_batched_removal_matches_one_at_a_time_removal():
    batched, ids = _hub_graph()
    single, _ = _hub_graph()
    doomed = ids[1:4]

    batched.remove_nodes(doomed)
    for node_id in doomed:
        single.remove_node(node_id)

    assert batched.node_count() == 3
    assert batched.edge_count() == 9
    assert graph_to_payload(batched) == graph_to_payload(single)
    for node_id in (ids[0], ids[4], ids[5]):
        assert len(list(batched.out_neighbors(node_id))) == 3
        assert len(list(batched.in_neighbors(node_id))) == 3


def test_merge_skips_duplicate_edges_and_keeps_distinct_evidence():
    graph, _ = _hub_graph()
    fragment = Graph()
    a = fragment.add_node(Node.new(NodeKind.FUNCTION, "f0"))
    b = fragment.add_node(Node.new(NodeKind.FUNCTION, "f1"))
    fragment.add_edge(a, b, Edge.extracted(EdgeKind.CALLS))
    fragment.add_edge(a, b, Edge.inferred(EdgeKind.CALLS, 0.5))
    fragment.add_edge(a, b, Edge.inferred(EdgeKind.CALLS, 0.5))
    before = graph.edge_count()

    graph.merge(fragment)

    assert graph.edge_count() == before + 1


def test_snapshots_are_compressed_and_old_text_snapshots_still_load(tmp_path):
    graph = _build(tmp_path)
    with GraphStore(tmp_path / "graph.db") as store:
        store.create_snapshot("compressed", graph)
        legacy = json.dumps(graph_to_payload(graph))
        store.conn.execute(
            "INSERT INTO graph_snapshots(label, created_at, payload) VALUES ('legacy', '', ?)",
            (legacy,),
        )
        stored = store.conn.execute(
            "SELECT payload FROM graph_snapshots WHERE label = 'compressed'"
        ).fetchone()[0]

        assert isinstance(stored, bytes) and len(stored) < len(legacy)
        for label in ("compressed", "legacy"):
            assert graph_to_payload(store.load_snapshot(label)) == graph_to_payload(graph)


def test_gc_pause_restores_the_previous_state():
    assert gc.isenabled()
    with gc_paused():
        with gc_paused():
            assert not gc.isenabled()
        assert not gc.isenabled()
    assert gc.isenabled()


def test_parallel_extraction_matches_serial_extraction(tmp_path):
    for index in range(MIN_FILES + 2):
        (tmp_path / f"m{index}.py").write_text(
            f"from m0 import f0\n\ndef f{index}():\n    return f0() + f0()\n"
        )

    serial = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1).build(tmp_path)
    pipeline = ExtractionPipeline(LanguageRegistry(), strict=True, workers=2, processes=True)
    parallel = pipeline.build(tmp_path)

    assert graph_to_payload(parallel) == graph_to_payload(serial)
    assert len(pipeline._file_hashes) == MIN_FILES + 2


def test_failed_workers_fall_back_to_this_process(tmp_path, monkeypatch):
    for index in range(MIN_FILES):
        (tmp_path / f"m{index}.py").write_text(f"def f{index}():\n    return {index}\n")

    def broken(*_args, **_kwargs):
        raise OSError("no processes here")
        yield

    monkeypatch.setattr("graphician.extraction.pipeline.extract_in_processes", broken)

    graph = ExtractionPipeline(LanguageRegistry(), workers=2, processes=True).build(tmp_path)

    assert graph.find_by_qname(f"file::m{MIN_FILES - 1}.py::f{MIN_FILES - 1}") is not None


def test_repeated_updates_do_not_accumulate_edges(tmp_path, monkeypatch):
    def match_hooks(graph):
        matched = [str(i.value) for i, node in graph.nodes() if node.name.startswith("hook_")]
        return [PatternMatch("hooks", "Hooks", "test", "lifecycle", matched, [], [], 1.0, [])]

    monkeypatch.setattr("graphician.extraction.pipeline.detect_patterns", match_hooks)
    (tmp_path / "hooks.py").write_text("def hook_one():\n    return 1\n")
    other = tmp_path / "other.py"
    other.write_text("def unrelated():\n    return 1\n")
    graph = ExtractionPipeline(LanguageRegistry()).build(tmp_path)
    built = graph.edge_count()

    for value in (2, 3):
        other.write_text(f"def unrelated():\n    return {value}\n")
        graph = ExtractionPipeline(LanguageRegistry()).update(tmp_path, graph, ["other.py"], [])

    assert graph.edge_count() == built
    pattern = graph.find_by_qname("pattern::hooks")
    assert len(list(graph.in_neighbors(pattern))) == 1
