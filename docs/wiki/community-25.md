# Community 25

## Overview

- **Size**: 238 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| main | function | src/graphician/interfaces/cli/__init__.py | 94-445 |
| _edge_row_to_edge | method | src/graphician/persistence/store.py | 878-888 |
| monotonic | function | - | - |
| AssertionError | class | <python-stdlib:AssertionError> | 0-0 |
| test_mixed_models_require_selection_and_never_cross_spaces | function | tests/test_embedding_search_regressions.py | 48-59 |
| unexpected | function | tests/test_hook_rebuild_lock.py | 88-89 |
| load_snapshot | method | src/graphician/persistence/store.py | 1173-1186 |
| _dispatch_tool | method | src/graphician/interfaces/transport/mcp.py | 206-224 |
| test_snapshots_are_compressed_and_old_text_snapshots_still_load | function | tests/test_on_demand_analysis.py | 146-161 |
| _graph_json | function | src/graphician/interfaces/cli/serve.py | 142-216 |
| cmd_daemon | function | src/graphician/interfaces/cli/__init__.py | 1265-1268 |
| _reap | function | src/graphician/interfaces/transport/jsonl_worker.py | 103-117 |
| _load_cached | function | src/graphician/interfaces/cli/response/__init__.py | 153-170 |
| save | function | tests/test_response_cache_freshness.py | 28-30 |
| test_temporal_helpers_are_noops_for_empty_inputs | function | tests/test_persistence_contracts.py | 334-340 |
| store_with_nodes | function | tests/test_embedding_search_regressions.py | 16-22 |
| _test_coverage | function | src/graphician/evaluation.py | 459-532 |
| _cache_put | function | src/graphician/interfaces/cli/response/__init__.py | 173-181 |
| test_explorer_finds_behavior_and_keeps_browser_hit_fields | function | tests/test_explorer_search.py | 31-47 |
| test_graph_changed_during_load_is_not_cached_under_new_database_stamp | function | tests/test_response_cache_freshness.py | 72-93 |
| test_extraction_changes_cannot_be_reported_as_fresh | function | tests/test_index_extraction_freshness.py | 29-40 |
| _daemon_start | function | src/graphician/interfaces/cli/daemon.py | 153-169 |
| _contents | function | tests/test_incremental_in_place.py | 71-85 |
| _row_to_node | method | src/graphician/persistence/store.py | 863-876 |
| test_forward_statement_slice_orders_consumers_and_respects_record_budget | function | tests/test_statement_slice_response.py | 60-70 |
| _find_nearest_tsconfig | function | src/graphician/extraction/languages/tsconfig_resolver.py | 188-216 |
| _handle_query | function | src/graphician/interfaces/transport/jsonl_worker.py | 151-167 |
| test_query_context_tool_returns_source_and_leaves_legacy_target_api_available | function | tests/test_source_context.py | 78-94 |
| legacy_constructor | function | tests/test_edge_confidence_scores.py | 163-167 |
| _impact_accuracy_learned | function | src/graphician/evaluation.py | 535-659 |
| _send_error | method | src/graphician/interfaces/transport/mcp.py | 1195-1209 |
| test_coverage_cli_reads_built_database | function | tests/test_coverage.py | 101-114 |
| test_zero_record_budget_does_not_report_matched_criterion_as_absent | function | tests/test_statement_slice_response.py | 136-140 |
| active_edges_for_sources | method | src/graphician/persistence/store.py | 1541-1580 |
| GraphicianMCP | class | src/graphician/interfaces/transport/mcp.py | 61-1209 |
| TsconfigData | class | src/graphician/extraction/languages/tsconfig_resolver.py | 132-136 |
| test_updates_keep_a_snapshot_only_when_asked | function | tests/test_fragment_refresh.py | 197-208 |
| _find_tsconfig_for_module | function | src/graphician/extraction/languages/tsconfig_resolver.py | 139-185 |
| Index | class | <python-stdlib:Index> | 0-0 |
| test_legacy_index_without_fingerprint_is_refreshed | function | tests/test_cli_force_build.py | 73-93 |
| test_invalid_statement_line_is_an_explicit_tool_error | function | tests/test_statement_slice_response.py | 52-56 |
| test_parameter_criterion_is_exposed_and_prioritized_in_tool_response | function | tests/test_statement_slice_response.py | 79-86 |
| test_force_build_reextracts_unchanged_sources | function | tests/test_cli_force_build.py | 8-42 |
| test_unchanged_queries_reuse_cache_across_empty_wal_lifetimes | function | tests/test_response_cache_freshness.py | 96-110 |
| test_missing_hook_project_is_rejected_without_creating_it | function | tests/test_hook_rebuild_lock.py | 98-106 |
| stdin.readline | function | - | - |
| _search_json | function | src/graphician/interfaces/cli/serve.py | 219-267 |
| test_snapshot_from_rows_matches_snapshot_of_the_loaded_graph | function | tests/test_fragment_refresh.py | 183-193 |
| test_search_response_schema_is_stable_across_languages | function | tests/test_cli_json_golden.py | 163-177 |
| test_column_criterion_is_exposed_with_utf8_source_spans | function | tests/test_statement_slice_response.py | 98-107 |

*... and 188 more members.*

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/__init__.py::main** (criticality: 0.95, depth: 2)
- **flow::file::src/graphician/interfaces/cli/response/statement_slice.py::handle_statement_slice** (criticality: 0.90, depth: 2)
- **flow::file::src/graphician/evaluation.py::_build_performance** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/evaluation.py::_flow_completeness** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/evaluation.py::_graph_coverage** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/evaluation.py::_impact_accuracy_learned** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/evaluation.py::_multi_hop** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/evaluation.py::_test_coverage** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_daemon** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::do_GET** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::append` (44 edge(s))
- `call::get` (41 edge(s))
- `call::add_argument` (37 edge(s))
- `call::write_text` (26 edge(s))
- `call::execute` (24 edge(s))
- `file::tests/test_statement_slice_response.py::graph_for` (21 edge(s))
- `call::save_graph` (19 edge(s))
- `stub::import::json::dumps` (18 edge(s))
- `call::setattr` (16 edge(s))
- `call::load_graph` (16 edge(s))
- `file::src/graphician/core/graph.py::Graph` (15 edge(s))
- `call::mkdir` (14 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (13 edge(s))
- `call::items` (12 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (12 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (5 edge(s))
- `file::tests/test_response_cache_freshness.py::test_stale_graph_is_released_even_when_reloading_fails` (4 edge(s))
- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (4 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::diagnostics_json` (4 edge(s))
- `file::tests/test_hook_rebuild_lock.py::test_failed_hook_update_requeues_drained_paths` (3 edge(s))
- `file::evaluate/audit_statement_query.py::audit` (3 edge(s))
- `file::evaluate/benchmark_source_context.py::benchmark` (3 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (3 edge(s))
- `file::evaluate/experiment_issue_title.py::experiment` (3 edge(s))
- `file::src/graphician/interfaces/cli/response/reports.py::generate_report_markdown` (3 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::cmd_wiki` (3 edge(s))
- `file::tests/test_call_accuracy_evaluation.py::indexed` (3 edge(s))
- `file::tests/test_data_flow_slice.py::test_persisted_slice_dispatch_preserves_budgeted_nodes_with_nonzero_offset` (3 edge(s))
- `file::tests/test_data_flow_slice.py::test_source_evidence_survives_persistence_and_counts_toward_budget` (3 edge(s))
- `file::evaluate/compare_extraction_backends.py::compare` (3 edge(s))
