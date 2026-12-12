# Community 43

## Overview

- **Size**: 141 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| build_jedi_script | function | src/graphician/extraction/jedi/script_gen.py | 14-112 |
| _load_store | function | src/graphician/interfaces/cli/__init__.py | 448-453 |
| cmd_tool | function | src/graphician/interfaces/cli/__init__.py | 1078-1089 |
| RustAnalyzerOptions | class | src/graphician/extraction/rust_analyzer.py | 26-28 |
| get_changed_files | method | src/graphician/persistence/store.py | 925-933 |
| test_exported_class_aliases_resolve_methods | function | tests/test_javascript_import_regressions.py | 183-191 |
| update | method | src/graphician/extraction/pipeline.py | 510-615 |
| _probe_with_extensions | function | src/graphician/extraction/languages/tsconfig_resolver.py | 370-391 |
| archive_nodes | method | src/graphician/persistence/store.py | 1447-1474 |
| cmd_bridge_nodes | function | src/graphician/interfaces/cli/__init__.py | 938-945 |
| test_package_json_extracts_full_manifest_contract | function | tests/test_extractor_contracts.py | 132-160 |
| _watch_polling | function | src/graphician/interfaces/cli/watch.py | 297-354 |
| _cache_key | function | src/graphician/interfaces/cli/response/__init__.py | 133-134 |
| _labels | function | src/graphician/evaluation_retrieval.py | 60-91 |
| cmd_god_nodes | function | src/graphician/interfaces/cli/__init__.py | 948-955 |
| update_in_place | function | src/graphician/interfaces/cli/refresh.py | 88-186 |
| _foreground_index_lock | function | src/graphician/interfaces/cli/__init__.py | 457-471 |
| Path | function | - | - |
| test_reassigned_export_binding_does_not_retarget_original_import | function | tests/test_javascript_import_regressions.py | 315-323 |
| Path.cwd | function | - | - |
| cost | function | src/graphician/interfaces/cli/response/statement_slice.py | 87-88 |
| test_static_imports_resolve_the_exported_symbol | function | tests/test_javascript_import_regressions.py | 54-62 |
| test_anonymous_default_callable_is_reachable_through_barrel | function | tests/test_javascript_import_regressions.py | 377-386 |
| _cmd_rebuild_locked | function | src/graphician/interfaces/cli/__init__.py | 657-733 |
| test_namespace_imports_resolve_public_members | function | tests/test_javascript_import_regressions.py | 69-76 |
| cmd_spring_di_resolve | function | src/graphician/interfaces/cli/__init__.py | 1203-1208 |
| signature | function | - | - |
| _definition_provenance | function | src/graphician/evaluation_retrieval.py | 193-220 |
| notify | method | src/graphician/extraction/rust_analyzer.py | 228-229 |
| test_wildcard_cycle_preserves_reachable_exit | function | tests/test_javascript_import_regressions.py | 303-312 |
| cmd_counterfactual | function | src/graphician/interfaces/cli/__init__.py | 998-1005 |
| _cmd_update_locked | function | src/graphician/interfaces/cli/__init__.py | 601-636 |
| cmd_architecture | function | src/graphician/interfaces/cli/__init__.py | 900-925 |
| cmd_dead_code | function | src/graphician/interfaces/cli/__init__.py | 988-995 |
| cmd_eval | function | src/graphician/interfaces/cli/__init__.py | 1211-1226 |
| main | function | evaluate/benchmark_bounded_graph_context.py | 140-157 |
| cmd_motifs | function | src/graphician/interfaces/cli/__init__.py | 1022-1029 |
| module_stem | function | src/graphician/extraction/call_resolution.py | 175-185 |
| _watch_event_driven | function | src/graphician/interfaces/cli/watch.py | 231-291 |
| cmd_generic_operation | function | src/graphician/interfaces/cli/__init__.py | 1099-1109 |
| refresh_graph | function | src/graphician/interfaces/cli/refresh.py | 58-77 |
| cmd_rebuild_fts | function | src/graphician/interfaces/cli/__init__.py | 1160-1162 |
| test_import_stubs_cannot_become_global_project_candidates_on_a_later_pass | function | tests/test_javascript_import_regressions.py | 229-240 |
| .response | module | . | 1-1 |
| cmd_build_full | function | src/graphician/interfaces/cli/__init__.py | 571-590 |
| _is_relevant_source | function | src/graphician/interfaces/cli/watch.py | 360-379 |
| _send_json | method | src/graphician/interfaces/transport/http.py | 224-232 |
| benchmark | function | evaluate/benchmark_bounded_graph_context.py | 20-137 |
| extraction_fingerprint | function | src/graphician/extraction/fingerprint.py | 27-52 |
| test_error_samples_are_bounded_even_for_many_recoveries | function | tests/test_parse_quality.py | 90-102 |

*... and 91 more members.*

## Execution Flows

- **flow::file::evaluate/benchmark_bounded_graph_context.py::main** (criticality: 0.95, depth: 6)
- **flow::file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_architecture** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_articulation** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_bridge_nodes** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_callees** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_callers** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_communities** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_context** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_counterfactual** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `call::resolve` (36 edge(s))
- `call::get` (33 edge(s))
- `call::load_graph` (29 edge(s))
- `call::hexdigest` (26 edge(s))
- `call::close` (24 edge(s))
- `stub::python::list` (21 edge(s))
- `file::tests/test_javascript_import_regressions.py::targets` (20 edge(s))
- `call::append` (20 edge(s))
- `call::as_posix` (17 edge(s))
- `call::relative_to` (17 edge(s))
- `call::items` (16 edge(s))
- `stub::import::hashlib::sha256` (16 edge(s))
- `call::encode` (14 edge(s))
- `stub::rust::fs` (13 edge(s))
- `call::write_text` (10 edge(s))

### Incoming

- `file::evaluate/experiment_graph_reranking.py::experiment` (6 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (5 edge(s))
- `file::src/graphician/evaluation_calls.py::evaluate_calls` (5 edge(s))
- `file::evaluate/audit_statement_query.py::audit` (4 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_detect_changes` (3 edge(s))
- `file::evaluate/audit_entity_flow.py::audit` (3 edge(s))
- `file::evaluate/benchmark_statement_fixture_inputs.py::benchmark` (3 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (3 edge(s))
- `file::evaluate/compare_extraction_backends.py::compare` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_embed_external` (2 edge(s))
- `file::src/graphician/extraction/languages/tsconfig_resolver.py::_resolve_alias` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_database_stamp` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_build` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_update` (2 edge(s))
- `file::benchmarks/native_persistence.py::main` (2 edge(s))
