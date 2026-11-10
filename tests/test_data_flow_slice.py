"""Owner-scoped entity dependencies share the context record-budget contract."""

import json

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction.data_flow import extract_data_flow
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli.response import _data_flow_slice, tool_response
from graphician.persistence.store import GraphStore


def fixture():
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    source = "def work(source):\n    value = source\n    renamed = value\n    return renamed\n"
    extract_data_flow(graph, owner, source, source_path="app.py")
    return graph


def test_backward_entity_slice_follows_renames_without_function_hub_expansion():
    graph = fixture()
    other = graph.add_node(Node.new(NodeKind.VARIABLE, "unrelated")
                           .with_property("function_id", "another_owner"))
    target = graph.find_by_qname("return::file::app.py::work")
    graph.add_edge(other, target, Edge.extracted(EdgeKind.DATA_FLOW))
    result = _data_flow_slice(graph, {"target": "return::file::app.py::work", "max_hops": 8})
    assert {node["name"] for node in result["nodes"]} == {"return_value", "renamed", "value", "source"}
    assert result["owner"] == "file::app.py::work"
    assert result["granularity"] == "entity"
    assert result["semantics"] == "may_flow"
    assert len(result["edges"]) == 3


def test_forward_entity_slice_and_record_budget():
    graph = fixture()
    for budget in (0, 100, 1000):
        result = _data_flow_slice(graph, {"target": "param::file::app.py::work::source",
                                          "direction": "forward", "max_hops": 8,
                                          "token_budget": budget})
        measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                       for record in result["nodes"] + result["edges"])
        assert measured == result["used_tokens"] <= budget
    assert {node["name"] for node in result["nodes"]} == {"return_value", "renamed", "value", "source"}


def test_persisted_slice_dispatch_preserves_budgeted_nodes_with_nonzero_offset(tmp_path):
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(fixture())
    result = tool_response(str(database), "data_flow_slice", {
        "target": "return::file::app.py::work", "max_hops": 8,
        "offset": 1, "response_limit": 10,
    })
    assert len(result["nodes"]) == 4
    assert result["operation"] == "data_flow_slice"


def test_slice_rejects_non_variable_targets_and_invalid_direction():
    graph = fixture()
    assert "error" in _data_flow_slice(graph, {"target": "file::app.py::work"})
    with pytest.raises(ValueError, match="direction"):
        _data_flow_slice(graph, {"target": "return::file::app.py::work", "direction": "sideways"})


@pytest.mark.parametrize("direction, target", [
    ("backward", "return::file::app.py::work"),
    ("forward", "param::file::app.py::work::source"),
    ("both", "var::file::app.py::work::value"),
])
def test_hop_limit_reports_omitted_dependencies(direction, target):
    graph = fixture()
    shallow = _data_flow_slice(graph, {"target": target, "direction": direction, "max_hops": 1})
    assert shallow["truncated"] is True
    assert "max_hops" in shallow["truncation_reasons"]
    complete = _data_flow_slice(graph, {"target": target, "direction": direction, "max_hops": 8})
    assert complete["truncated"] is False
    assert complete["truncation_reasons"] == []


def test_hop_limit_does_not_count_excluded_owners_or_function_hubs():
    graph = fixture()
    root = graph.find_by_qname("param::file::app.py::work::source")
    foreign = graph.add_node(Node.new(NodeKind.VARIABLE, "foreign")
                             .with_property("function_id", "other_owner"))
    owner = graph.find_by_qname("file::app.py::work")
    graph.add_edge(foreign, root, Edge.extracted(EdgeKind.DATA_FLOW))
    graph.add_edge(owner, root, Edge.extracted(EdgeKind.DATA_FLOW))
    # The parameter has no eligible incoming flow, regardless of function hubs.
    result = _data_flow_slice(graph, {"target": str(root.value), "direction": "backward", "max_hops": 0})
    assert result["truncated"] is False
    result = _data_flow_slice(graph, {"target": str(root.value), "direction": "forward", "max_hops": 0})
    assert result["truncated"] is True
    assert result["truncation_reasons"] == ["max_hops"]


def test_normal_pipeline_build_produces_queryable_python_dependency_chain(tmp_path):
    (tmp_path / "app.py").write_text(
        "def work(source):\n    value = source\n    renamed = value\n    return renamed\n")
    graph = ExtractionPipeline(LanguageRegistry()).build(tmp_path)
    result = _data_flow_slice(graph, {"target": "return::file::app.py::work", "max_hops": 8})
    assert {node["name"] for node in result["nodes"]} == {"return_value", "renamed", "value", "source"}
    assert len(result["edges"]) == 3


def test_source_evidence_survives_persistence_and_counts_toward_budget(tmp_path):
    graph = Graph()
    source = "def work(source):\n    value = source\n    renamed = value\n    return renamed\n"
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work")
                           .with_source("app.py", 10, 13).with_source_text(source))
    extract_data_flow(graph, owner, source, source_path="app.py")
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    result = tool_response(str(database), "data_flow_slice", {
        "target": "return::file::app.py::work", "max_hops": 8,
        "include_evidence": True, "token_budget": 4000,
    })
    evidence = [edge["flow_evidence"] for edge in result["edges"]]
    assert {site["source_text"] for site in evidence} == {"value = source", "renamed = value", "renamed"}
    assert {site["line_start"] for site in evidence} == {11, 12, 13}
    assert all(site["source_uri"] == "app.py" and site["scope"] == "first_extracted_site" for site in evidence)
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= 4000
    assert result["evidence_returned"] == 3


def test_evidence_is_optional_and_omission_preserves_an_edge_when_metadata_fits():
    graph = fixture()
    params = {"target": "return::file::app.py::work", "max_hops": 1}
    plain = _data_flow_slice(graph, params)
    assert all("flow_evidence" not in edge for edge in plain["edges"])
    result = _data_flow_slice(graph, {**params, "include_evidence": True,
                                      "token_budget": plain["used_tokens"]})
    assert result["nodes"] == plain["nodes"]
    assert result["edges"] == plain["edges"]
    assert result["evidence_omitted_for_budget"] == 1
    assert "evidence_budget" in result["truncation_reasons"]


def test_flow_evidence_uses_relative_lines_when_owner_source_is_unverified():
    result = _data_flow_slice(fixture(), {"target": "return::file::app.py::work",
                                        "max_hops": 8, "include_evidence": True})
    evidence = [edge["flow_evidence"] for edge in result["edges"]]
    assert all("line_start" not in site and "source_uri" not in site for site in evidence)
    assert {site["snippet_line_start"] for site in evidence} == {2, 3, 4}


def test_pipeline_evidence_lines_match_decorated_function_source(tmp_path):
    (tmp_path / "app.py").write_text(
        "# header\n@decorate\ndef work(source):\n    value = source\n    return value\n")
    graph = ExtractionPipeline(LanguageRegistry()).build(tmp_path)
    result = _data_flow_slice(graph, {"target": "return::file::app.py::work",
                                    "max_hops": 8, "include_evidence": True})
    locations = {edge["flow_evidence"]["source_text"]: edge["flow_evidence"]["line_start"]
                 for edge in result["edges"]}
    assert locations == {"value = source": 4, "value": 5}


@pytest.mark.parametrize("variable, expected", [
    ("renamed", "var::file::app.py::work::renamed"),
    ("source", "param::file::app.py::work::source"),
    ("return_value", "return::file::app.py::work"),
])
def test_slice_accepts_owner_and_variable_without_internal_prefix(variable, expected):
    result = _data_flow_slice(fixture(), {"target": "file::app.py::work", "variable": variable})
    assert result["target"] == expected


def test_same_named_parameter_and_local_require_explicit_disambiguation():
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    extract_data_flow(graph, owner, "def work(value):\n    value = value + 1\n    return value\n", source_path="app.py")
    params = {"target": "file::app.py::work", "variable": "value"}
    ambiguous = _data_flow_slice(graph, params)
    assert "ambiguous" in ambiguous["error"]
    assert set(ambiguous["candidates"]) == {"param::file::app.py::work::value", "var::file::app.py::work::value"}
    for kind, prefix in (("parameter", "param"), ("local", "var")):
        result = _data_flow_slice(graph, {**params, "variable_kind": kind})
        assert result["target"] == f"{prefix}::file::app.py::work::value"


def test_owner_variable_lookup_does_not_fall_back_to_other_kinds_or_owners():
    graph = fixture()
    result = _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "source",
                                    "variable_kind": "local"})
    assert "not found" in result["error"]
    assert result["candidates"] == []
    with pytest.raises(ValueError, match="variable_kind"):
        _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "source", "variable_kind": "guess"})


@pytest.mark.parametrize("budget", [0, 200, 500, 2000])
def test_unicode_evidence_respects_json_record_budget(budget):
    graph = Graph()
    source = 'def work(value):\n    résultat = f"' + "😀" * 80 + '{value}"\n    return résultat\n'
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::café.py::work")
                           .with_source("café.py", 1, 3).with_source_text(source))
    extract_data_flow(graph, owner, source, source_path="café.py")
    result = _data_flow_slice(graph, {"target": "file::café.py::work", "variable": "return_value",
                                    "include_evidence": True, "max_hops": 8, "token_budget": budget})
    measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4
                   for record in result["nodes"] + result["edges"])
    assert measured == result["used_tokens"] <= budget
    for edge in result["edges"]:
        if site := edge.get("flow_evidence"):
            assert site["source_uri"] == "café.py"
            assert site["source_text"] in source
            assert site["source_text"].encode().decode() == site["source_text"]


def test_long_unicode_source_evidence_caps_characters_without_splitting_codepoints():
    graph = Graph()
    source = 'def work(value):\n    résultat = f"' + "😀" * 2500 + '{value}"\n    return résultat\n'
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work")
                           .with_source("app.py", 1, 3).with_source_text(source))
    extract_data_flow(graph, owner, source, source_path="app.py")
    result = _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "return_value",
                                    "include_evidence": True, "max_hops": 8, "token_budget": 32000})
    evidence = [edge["flow_evidence"] for edge in result["edges"]]
    clipped = next(site for site in evidence if site["source_truncated"])
    assert len(clipped["source_text"]) == 2000
    assert clipped["source_text"].endswith("😀")
    assert clipped["source_text"].encode().decode() == clipped["source_text"]
    assert clipped["snippet_line_start"] == clipped["snippet_line_end"] == 2
    # Owner snippets are byte-capped by Node; a longer analysis input cannot
    # claim absolute coordinates from that incomplete snapshot.
    assert graph.node(owner).source_text != source
    assert "line_start" not in clipped and "source_uri" not in clipped


def test_mismatched_owner_snapshot_cannot_supply_absolute_evidence_locations():
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work")
                           .with_source("stale.py", 500, 502).with_source_text("old snapshot"))
    source = "def work(value):\n    result = value\n    return result\n"
    extract_data_flow(graph, owner, source, source_path="app.py")
    result = _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "return_value",
                                    "include_evidence": True, "max_hops": 8})
    for edge in result["edges"]:
        site = edge["flow_evidence"]
        assert "source_uri" not in site and "line_start" not in site and "line_end" not in site


def test_slice_reports_owner_analysis_diagnostics_after_persistence(tmp_path):
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    source = "def work(value):\n    try:\n        copied = value\n    except Exception:\n        copied = None\n    return copied\n"
    extract_data_flow(graph, owner, source, source_path="app.py")
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    result = tool_response(str(database), "data_flow_slice", {
        "target": "file::app.py::work", "variable": "return_value"})
    assert result["analysis_status"] == "available"
    assert result["analysis"]["engine"] == "python_entity_flow"
    assert result["analysis"]["construct_limits"] == ["exception_control_flow"]
    assert result["analysis"]["parse_has_errors"] is False


def test_owner_diagnostics_do_not_absorb_unsupported_constructs_from_nested_scopes():
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    source = "def work(value):\n    def nested():\n        try:\n            pass\n        except Exception:\n            pass\n    return value\n"
    extract_data_flow(graph, owner, source, source_path="app.py")
    result = _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "return_value"})
    assert result["analysis"]["construct_limits"] == ["nested_definition_binding"]


def test_legacy_flow_without_analysis_metadata_reports_diagnostics_unavailable():
    graph = Graph()
    owner_name = "file::app.py::work"
    graph.add_node(Node.new(NodeKind.FUNCTION, owner_name))
    graph.add_node(Node.new(NodeKind.VARIABLE, "return::" + owner_name)
                   .with_property("function_id", owner_name))
    result = _data_flow_slice(graph, {"target": "return::" + owner_name})
    assert result["analysis_status"] == "unavailable"
    assert "analysis" not in result


def test_recovered_syntax_is_visible_in_owner_analysis_diagnostics():
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    source = "def work(source):\n    value = source\n    broken = (\n"
    extract_data_flow(graph, owner, source, source_path="app.py")
    result = _data_flow_slice(graph, {"target": "file::app.py::work", "variable": "value"})
    assert result["analysis_status"] == "available"
    assert result["analysis"]["parse_has_errors"] is True
