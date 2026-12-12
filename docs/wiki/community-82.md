# Community 82

## Overview

- **Size**: 29 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| bind | method | src/graphician/analysis/python_statement_slice.py | 316-350 |
| walk | method | src/graphician/analysis/python_statement_slice.py | 493-589 |
| loop | method | src/graphician/analysis/python_statement_slice.py | 378-416 |
| site | method | src/graphician/analysis/python_statement_slice.py | 210-222 |
| test_incremental_matches_clean_build_for_dependent_callers | function | tests/test_incremental_update_regressions.py | 27-46 |
| test_deleted_forwarder_invalidates_transitive_consumers | function | tests/test_incremental_update_regressions.py | 135-147 |
| reads | method | src/graphician/analysis/python_statement_slice.py | 224-230 |
| expression | method | src/graphician/analysis/python_statement_slice.py | 241-250 |
| test_new_module_invalidates_previously_unresolved_import | function | tests/test_incremental_update_regressions.py | 114-122 |
| test_incremental_reexport_retarget_matches_clean_build | function | tests/test_incremental_update_regressions.py | 86-110 |
| _merge_flows | function | src/graphician/analysis/python_statement_slice.py | 114-119 |
| log1p | function | - | - |
| _expression | method | src/graphician/analysis/python_statement_slice.py | 252-314 |
| _join | function | src/graphician/analysis/python_statement_slice.py | 106-111 |
| _best_window | function | src/graphician/analysis/source_excerpts.py | 25-48 |
| _Analysis | class | src/graphician/analysis/python_statement_slice.py | 192-589 |
| topology | function | evaluate/benchmark_module_resolution.py | 81-84 |
| _located | function | tests/test_change_analysis_contracts.py | 9-12 |
| block | method | src/graphician/analysis/python_statement_slice.py | 369-376 |
| match_flow | method | src/graphician/analysis/python_statement_slice.py | 466-491 |
| try_flow | method | src/graphician/analysis/python_statement_slice.py | 418-464 |
| test_update_reuses_hashes_and_skips_unrelated_file_extraction | function | tests/test_incremental_update_regressions.py | 49-71 |
| sequence | method | src/graphician/analysis/python_statement_slice.py | 232-239 |
| Counter | function | - | - |
| assignment | method | src/graphician/analysis/python_statement_slice.py | 352-367 |
| diesel | class | <rust-stdlib:diesel> | 0-0 |
| test_added_qualified_python_module_uses_loaded_import_path | function | tests/test_incremental_update_regressions.py | 125-132 |
| structure | function | tests/test_incremental_update_regressions.py | 19-23 |

## Execution Flows

- **flow::file::tests/test_incremental_update_regressions.py::structure** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_incremental_update_regressions.py::test_added_qualified_python_module_uses_loaded_import_path** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_incremental_update_regressions.py::test_deleted_forwarder_invalidates_transitive_consumers** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_incremental_update_regressions.py::test_incremental_matches_clean_build_for_dependent_callers** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_incremental_update_regressions.py::test_incremental_reexport_retarget_matches_clean_build** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_incremental_update_regressions.py::test_new_module_invalidates_previously_unresolved_import** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_incremental_update_regressions.py::test_update_reuses_hashes_and_skips_unrelated_file_extraction** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_change_analysis_contracts.py::_located** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `call::write_text` (15 edge(s))
- `call::items` (12 edge(s))
- `stub::python::builtins` (8 edge(s))
- `call::add` (6 edge(s))
- `stub::python::list` (6 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::tick` (6 edge(s))
- `call::build` (6 edge(s))
- `file::tests/test_incremental_update_regressions.py::pipeline` (6 edge(s))
- `call::append` (5 edge(s))
- `call::get` (4 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_local_target` (4 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_stores` (4 edge(s))
- `stub::rust::HashSet` (3 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_assignment_projection` (2 edge(s))
- `call::find_by_qname` (2 edge(s))

### Incoming

- `file::src/graphician/analysis/python_statement_slice.py::statement_slice` (2 edge(s))
- `file::evaluate/audit_entity_flow.py::audit` (2 edge(s))
- `file::evaluate/audit_statement_slice_coverage.py::main` (2 edge(s))
- `file::src/graphician/analysis/coverage.py::graph_coverage` (2 edge(s))
- `file::src/graphician/evaluation_bm25.py::BM25Baseline::search` (1 edge(s))
- `file::src/graphician/analysis/source_excerpts.py::fit_excerpt` (1 edge(s))
- `file::evaluate/benchmark_module_resolution.py::benchmark_build` (1 edge(s))
- `file::tests/test_change_analysis_contracts.py::test_diff_detection_maps_hunks_symbols_risk_and_flows` (1 edge(s))
- `file::evaluate/audit_statement_query.py::audit` (1 edge(s))
- `file::src/graphician/evaluation_bm25.py::BM25Baseline::__init__` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_LexicalBaseline::search` (1 edge(s))
- `file::graphician-native/src/analysis/dedup.rs::MinHash::from_label` (1 edge(s))
- `file::evaluate/benchmark_source_context.py::benchmark` (1 edge(s))
- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (1 edge(s))
- `file::src/graphician/_extract/extractors.py::_extract_file` (1 edge(s))
