# Community 14

## Overview

- **Size**: 893 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _out_ids | function | src/graphician/interfaces/cli/response/impact.py | 191-195 |
| test_library_stub_resolution_creates_typed_node | function | tests/test_native_engine.py | 359-371 |
| test_reused_pipeline_full_rebuild_discards_old_symbols | function | tests/test_incremental_update_regressions.py | 74-82 |
| test_function_with_call | method | tests/test_rust_parser.py | 184-201 |
| _detect_entry_points | function | src/graphician/analysis/flows/detection.py | 120-143 |
| _reach | function | src/graphician/interfaces/cli/response/reviews.py | 213-230 |
| call | function | tests/test_receiver_resolution_regressions.py | 31-36 |
| callback_350_70 | function | static/app.js | 350-350 |
| match_hooks | function | tests/test_on_demand_analysis.py | 203-205 |
| _stores_data_flow | function | src/graphician/extraction/on_demand.py | 53-59 |
| test_dynamic_assignment_targets_do_not_invent_static_symbols | function | tests/test_javascript_assignment_regressions.py | 68-79 |
| test_namespace_local_function_calls_use_their_own_scope | function | tests/test_typescript_import_bindings.py | 120-125 |
| test_framework_patterns_are_matched_on_query_and_not_stored | function | tests/test_on_demand_analysis.py | 202-217 |
| _extract_type_spec | function | src/graphician/extraction/languages/parsers/go.py | 318-345 |
| test_generic_inheritance_resolves_methods_and_type_edges | function | tests/test_python_generic_bases.py | 44-54 |
| _extract_dependencies | function | src/graphician/extraction/manifests/package_json.py | 128-164 |
| _walk_symbols | method | src/graphician/extraction/pipeline.py | 712-842 |
| _ensure_param_node | function | src/graphician/_extract/python.py | 273-292 |
| test_generator_creation_reads_only_its_immediate_outer_iterable | function | tests/test_python_data_flow.py | 381-386 |
| test_comprehension_target_does_not_resolve_to_import | function | tests/test_python_binding_scopes.py | 295-297 |
| load_temporal | method | src/graphician/persistence/store.py | 1416-1445 |
| test_oversized_first_candidate_does_not_starve_smaller_source | function | tests/test_source_context.py | 45-54 |
| test_content_index_excludes_synthetic_variables_and_quotes_fts_literals | function | tests/test_source_content_search.py | 85-91 |
| build_graph | function | benchmarks/native_persistence.py | 17-33 |
| test_parameter_annotation_resolves_receiver | method | tests/test_call_resolution.py | 213-231 |
| _out_ids | function | src/graphician/interfaces/cli/response/search.py | 207-211 |
| test_overload_source_upgrades_to_implementation | function | tests/test_python_binding_scopes.py | 167-188 |
| test_disjoint_branch_arms_do_not_share_local_definition_state | function | tests/test_python_data_flow.py | 108-115 |
| _coverage_graph | function | tests/test_coverage.py | 17-32 |
| test_trait_with_associated_types | method | tests/test_rust_parser.py | 648-662 |
| test_rust_required_method_and_foreign_signature | function | tests/test_rust_signature_definitions.py | 10-34 |
| test_legacy_labels_do_not_accept_similar_names_or_ambiguous_symbols | function | tests/test_retrieval_evaluation.py | 61-78 |
| _add_node | function | src/graphician/extraction/languages/parsers/typescript.py | 42-71 |
| test_generic_type_parameter_shadows_same_named_import | function | tests/test_python_binding_scopes.py | 73-75 |
| test_definition_creation_calls_have_their_evaluation_scope | function | tests/test_python_binding_scopes.py | 256-284 |
| topology | function | tests/test_call_resolution.py | 409-419 |
| _prune_adjacency | function | src/graphician/core/graph.py | 21-26 |
| test_pattern_max_nodes_exceeded | method | tests/test_dedup_and_patterns.py | 247-264 |
| test_typescript_heritage_does_not_guess_unimported_global_type | function | tests/test_typescript_call_scopes.py | 354-365 |
| make_graph | function | tests/test_type_resolution.py | 106-116 |
| test_no_calls_returns_definition_only | method | tests/test_refactoring.py | 114-120 |
| build_cross_language_registry | function | src/graphician/extraction/cross_language.py | 331-370 |
| test_operational_baseline_reports_store_and_resolution_metrics | function | tests/test_quality_baseline.py | 46-62 |
| test_search_tool_preserves_camel_case_query_with_persisted_index | function | tests/test_source_content_search.py | 45-51 |
| TestTier5ImportScoped | class | tests/test_call_resolution.py | 256-279 |
| bases | function | tests/test_supertype_binding_regressions.py | 34-37 |
| test_rewires_inherits_edge | method | tests/test_type_resolution.py | 35-52 |
| _make_fn | function | tests/test_call_resolution.py | 25-29 |
| .parsers.python | module | . | 1-1 |
| test_no_outgoing | method | tests/test_motif_dsl_and_paths.py | 398-403 |

*... and 843 more members.*

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/search.py::handle_search** (criticality: 0.90, depth: 6)
- **flow::file::src/graphician/extraction/import_resolution.py::ModuleResolver::__init__** (criticality: 0.85, depth: 2)
- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_dead_code** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/response/reviews.py::counterfactual_json** (criticality: 0.85, depth: 3)
- **flow::file::src/graphician/persistence/store.py::GraphStore::load_temporal** (criticality: 0.85, depth: 3)
- **flow::file::evaluate/experiment_parent_context.py::experiment::build_index::parent_documentation** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/interfaces/cli/__init__.py::_node_to_dict** (criticality: 0.65, depth: 2)
- **flow::file::static/app.js::callback_5_2::setupEventListeners::callback_350_70** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_exclude_ambiguous_edges** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_graph_with_edges** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::get` (146 edge(s))
- `call::write_text` (140 edge(s))
- `stub::python::list` (127 edge(s))
- `call::append` (105 edge(s))
- `call::with_source` (77 edge(s))
- `call::with_property` (54 edge(s))
- `call::extract` (54 edge(s))
- `stub::import::pathlib::Path` (53 edge(s))
- `call::items` (51 edge(s))
- `call::add` (50 edge(s))
- `call::startswith` (43 edge(s))
- `call::with_source_text` (32 edge(s))
- `file::src/graphician/core/id.py::NodeId` (21 edge(s))
- `call::extractor` (20 edge(s))
- `call::setattr` (20 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/javascript.py::_walk` (8 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (8 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::extract_file` (7 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_load_graph_native` (7 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_rust_let` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_rust_return` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_ts_let` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_ts_expression` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_ts_return` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_java_var` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_java_return` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_assignments` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_return_flow` (6 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_field_assignments` (6 edge(s))
- `file::tests/test_analysis_new.py::TestFindImpact::test_ignores_ambiguous_edges` (6 edge(s))
