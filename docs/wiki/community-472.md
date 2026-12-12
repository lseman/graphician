# Community 472

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| build | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/analysis/motifs/builtins.py::security_audit_motif` (1 edge(s))
- `file::src/graphician/analysis/motifs/builtins.py::diamond_inheritance_motif` (1 edge(s))
- `file::src/graphician/analysis/motifs/builtins.py::doc_function_triangle` (1 edge(s))
- `file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock::locked_build` (1 edge(s))
- `file::tests/test_hook_rebuild_lock.py::test_hook_holds_rebuild_lock_during_extraction_and_persistence::locked_build` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_incremental_matches_clean_build_for_dependent_callers` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_update_reuses_hashes_and_skips_unrelated_file_extraction` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_reused_pipeline_full_rebuild_discards_old_symbols` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_incremental_reexport_retarget_matches_clean_build` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_new_module_invalidates_previously_unresolved_import` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_added_qualified_python_module_uses_loaded_import_path` (1 edge(s))
- `file::tests/test_incremental_update_regressions.py::test_deleted_forwarder_invalidates_transitive_consumers` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMotif::test_builder_empty` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMotif::test_builder_with_nodes` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMotif::test_builder_with_edges` (1 edge(s))
