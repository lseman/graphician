# Community 58

## Overview

- **Size**: 23 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _data_flow_slice | function | src/graphician/interfaces/cli/response/__init__.py | 557-622 |
| test_long_unicode_source_evidence_caps_characters_without_splitting_codepoints | function | tests/test_data_flow_slice.py | 215-232 |
| test_forward_entity_slice_and_record_budget | function | tests/test_data_flow_slice.py | 37-46 |
| test_mismatched_owner_snapshot_cannot_supply_absolute_evidence_locations | function | tests/test_data_flow_slice.py | 235-245 |
| test_persisted_slice_dispatch_preserves_budgeted_nodes_with_nonzero_offset | function | tests/test_data_flow_slice.py | 49-58 |
| test_same_named_parameter_and_local_require_explicit_disambiguation | function | tests/test_data_flow_slice.py | 173-183 |
| param | function | - | - |
| test_slice_rejects_non_variable_targets_and_invalid_direction | function | tests/test_data_flow_slice.py | 61-65 |
| extract_data_flow | function | src/graphician/extraction/data_flow.py | 53-90 |
| test_source_evidence_survives_persistence_and_counts_toward_budget | function | tests/test_data_flow_slice.py | 108-128 |
| test_legacy_flow_without_analysis_metadata_reports_diagnostics_unavailable | function | tests/test_data_flow_slice.py | 273-281 |
| test_owner_variable_lookup_does_not_fall_back_to_other_kinds_or_owners | function | tests/test_data_flow_slice.py | 186-193 |
| test_unicode_evidence_respects_json_record_budget | function | tests/test_data_flow_slice.py | 197-212 |
| entity-data-flow-queries | section | doc::/home/seman/logician/ecosystem/graphician/README.md | 185-185 |
| test_evidence_is_optional_and_omission_preserves_an_edge_when_metadata_fits | function | tests/test_data_flow_slice.py | 131-141 |
| test_owner_diagnostics_do_not_absorb_unsupported_constructs_from_nested_scopes | function | tests/test_data_flow_slice.py | 264-270 |
| test_recovered_syntax_is_visible_in_owner_analysis_diagnostics | function | tests/test_data_flow_slice.py | 284-291 |
| test_hop_limit_reports_omitted_dependencies | function | tests/test_data_flow_slice.py | 73-80 |
| test_slice_reports_owner_analysis_diagnostics_after_persistence | function | tests/test_data_flow_slice.py | 248-261 |
| test_flow_evidence_uses_relative_lines_when_owner_source_is_unverified | function | tests/test_data_flow_slice.py | 144-149 |
| fixture | function | tests/test_data_flow_slice.py | 15-20 |
| test_slice_accepts_owner_and_variable_without_internal_prefix | function | tests/test_data_flow_slice.py | 168-170 |

## Execution Flows

- **flow::file::tests/test_data_flow_slice.py::fixture** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_evidence_is_optional_and_omission_preserves_an_edge_when_metadata_fits** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_flow_evidence_uses_relative_lines_when_owner_source_is_unverified** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_forward_entity_slice_and_record_budget** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_hop_limit_reports_omitted_dependencies** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_legacy_flow_without_analysis_metadata_reports_diagnostics_unavailable** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_data_flow_slice.py::test_long_unicode_source_evidence_caps_characters_without_splitting_codepoints** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_mismatched_owner_snapshot_cannot_supply_absolute_evidence_locations** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_owner_diagnostics_do_not_absorb_unsupported_constructs_from_nested_scopes** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_owner_variable_lookup_does_not_fall_back_to_other_kinds_or_owners** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph::add_node` (10 edge(s))
- `file::src/graphician/core/node.py::Node::new` (10 edge(s))
- `file::src/graphician/core/graph.py::Graph` (10 edge(s))
- `stub::python::list` (6 edge(s))
- `call::get` (5 edge(s))
- `call::encode` (5 edge(s))
- `call::with_source_text` (4 edge(s))
- `call::with_source` (4 edge(s))
- `stub::import::json::dumps` (3 edge(s))
- `call::save_graph` (3 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::tool_response` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `call::decode` (2 edge(s))
- `stub::import::pytest::raises` (2 edge(s))

### Incoming

- `file::evaluate/benchmark_statement_fixture_inputs.py::benchmark` (2 edge(s))
- `file::tests/test_data_flow_slice.py::test_backward_entity_slice_follows_renames_without_function_hub_expansion` (2 edge(s))
- `file::tests/test_data_flow_slice.py::test_hop_limit_does_not_count_excluded_owners_or_function_hubs` (2 edge(s))
- `file::tests/test_data_flow_slice.py::test_normal_pipeline_build_produces_queryable_python_dependency_chain` (1 edge(s))
- `file::tests/test_data_flow_slice.py::test_pipeline_evidence_lines_match_decorated_function_source` (1 edge(s))
- `file::tests/test_incremental_in_place.py` (1 edge(s))
- `file::src/graphician/_extract/python.py::extract_data_flow` (1 edge(s))
- `file::tests/test_native_engine.py::test_native_data_flow_matches_python_fallback` (1 edge(s))
- `file::tests/test_python_data_flow.py::extract` (1 edge(s))
- `file::tests/test_python_data_flow.py::test_prior_graph_variable_nodes_do_not_make_future_definitions_visible` (1 edge(s))
