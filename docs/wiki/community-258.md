# Community 258

## Overview

- **Size**: 42 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| graphician.extraction.languages | module | . | 1-1 |
| _create_stub_nodes | method | src/graphician/extraction/pipeline.py | 1271-1298 |
| test_failed_workers_fall_back_to_this_process | function | tests/test_on_demand_analysis.py | 187-199 |
| build | method | src/graphician/extraction/pipeline.py | 355-396 |
| test_pipeline_evidence_lines_match_decorated_function_source | function | tests/test_data_flow_slice.py | 152-160 |
| LanguageRegistry | class | src/graphician/extraction/languages/__init__.py | 44-181 |
| test_builtin_parser_factories_use_supported_package_apis | function | tests/test_language_registry.py | 9-14 |
| pipeline | function | tests/test_incremental_update_regressions.py | 15-16 |
| _start_worker | function | src/graphician/extraction/parallel.py | 41-45 |
| test_relative_import_and_alias_select_correct_duplicate_definition | function | tests/test_call_resolution.py | 146-168 |
| test_flows_are_traced_on_query_and_follow_graph_changes | function | tests/test_on_demand_analysis.py | 52-65 |
| test_parallel_extraction_matches_serial_extraction | function | tests/test_on_demand_analysis.py | 173-184 |
| _build | function | tests/test_on_demand_analysis.py | 36-38 |
| ExtractionPipeline | class | src/graphician/extraction/pipeline.py | 259-1298 |
| _dedup_generic_relations | method | src/graphician/extraction/pipeline.py | 1250-1269 |
| disable | function | - | - |
| test_normal_pipeline_build_produces_queryable_python_dependency_chain | function | tests/test_data_flow_slice.py | 99-105 |
| _extract_fragment | method | src/graphician/extraction/pipeline.py | 487-490 |
| test_python_extraction_scopes_methods_and_uses_call_placeholders | function | tests/test_pipeline_calls.py | 8-50 |
| get_spec_by_name | method | src/graphician/extraction/languages/__init__.py | 177-178 |
| project | function | tests/test_watch_extraction_refresh.py | 20-36 |
| _filter_cross_language_phantoms | method | src/graphician/extraction/pipeline.py | 1209-1248 |
| _resolve_type_placeholders | method | src/graphician/extraction/pipeline.py | 1161-1165 |
| _queue_file_changes | function | src/graphician/interfaces/cli/watch.py | 210-215 |
| test_pipeline_preserves_resolved_module_initializer | function | tests/test_typescript_call_scopes.py | 118-125 |
| _family | function | src/graphician/extraction/pipeline.py | 1222-1228 |
| tracing | class | <rust-stdlib:tracing> | 0-0 |
| _enrich_cross_language | method | src/graphician/extraction/pipeline.py | 1167-1170 |
| test_full_build_preserves_distinct_imported_supertypes | function | tests/test_supertype_binding_regressions.py | 81-97 |
| _resolve_calls | method | src/graphician/extraction/pipeline.py | 1135-1159 |
| collect_file_hashes | function | src/graphician/interfaces/cli/git.py | 16-27 |
| test_build_stores_no_flows_or_data_flow | function | tests/test_on_demand_analysis.py | 45-49 |
| .cross_language | module | . | 1-1 |
| test_tested_by_edges_link_only_the_calling_test | function | tests/test_pipeline_calls.py | 53-93 |
| _registry_from_args | function | src/graphician/interfaces/cli/__init__.py | 89-91 |
| test_stored_flows_match_traced_flows | function | tests/test_on_demand_analysis.py | 68-77 |
| resolve_contribution | method | src/graphician/extraction/pipeline.py | 398-414 |
| test_data_flow_slice_tool_works_on_a_saved_graph | function | tests/test_on_demand_analysis.py | 91-102 |
| test_supported_language_baseline_has_complete_definition_and_call_coverage | function | tests/test_language_coverage.py | 34-51 |

## Execution Flows

- **flow::file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_extract_fragment** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/extraction/pipeline.py::ExtractionPipeline::resolve_contribution** (criticality: 0.85, depth: 6)
- **flow::file::tests/test_call_resolution.py::test_relative_import_and_alias_select_correct_duplicate_definition** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_normal_pipeline_build_produces_queryable_python_dependency_chain** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_data_flow_slice.py::test_pipeline_evidence_lines_match_decorated_function_source** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_update_regressions.py::pipeline** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_language_coverage.py::test_supported_language_baseline_has_complete_definition_and_call_coverage** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_on_demand_analysis.py::_build** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_on_demand_analysis.py::test_build_stores_no_flows_or_data_flow** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_on_demand_analysis.py::test_data_flow_slice_tool_works_on_a_saved_graph** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::write_text` (14 edge(s))
- `call::node` (5 edge(s))
- `call::out_neighbors` (4 edge(s))
- `call::remove_edge_by_kind` (3 edge(s))
- `call::edges` (3 edge(s))
- `call::find_by_qname` (3 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::discover_files` (3 edge(s))
- `stub::python::list` (3 edge(s))
- `call::mkdir` (3 edge(s))
- `file::src/graphician/core/node.py::Node::new` (2 edge(s))
- `call::setattr` (2 edge(s))
- `call::resolve` (2 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_derive_tested_by_edges` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_data_flow_slice` (2 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update` (6 edge(s))
- `file::evaluate/benchmark_module_resolution.py::benchmark_build` (3 edge(s))
- `file::evaluate/experiment_graph_reranking.py::experiment` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_rebuild_locked` (3 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::cmd_watch` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_build_locked` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_build_full` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_update_locked` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_rebuild` (2 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::full_graph` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_incremental_matches_clean_build_for_dependent_callers` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_update_reuses_hashes_and_skips_unrelated_file_extraction` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_reused_pipeline_full_rebuild_discards_old_symbols` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_incremental_reexport_retarget_matches_clean_build` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_new_module_invalidates_previously_unresolved_import` (1 edge(s))
