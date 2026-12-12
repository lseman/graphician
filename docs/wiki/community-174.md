# Community 174

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| save_graph_incremental | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::benchmarks/native_persistence.py::timed_incremental` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_jedi_enrich` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_spring_di_resolve` (1 edge(s))
- `file::tests/test_edge_confidence_scores.py::test_sqlite_scores_roundtrip_and_incremental_update` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_enrichment_edges_survive_while_their_source_is_unchanged` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_compiler_upgrades_to_extracted_calls_survive_an_update` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_updates_rebuild_when_the_stored_graph_cannot_be_patched` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_enrichment_edges_of_the_edited_file_are_dropped` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_native_store_failure_uses_python_fallback` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_incremental_save_respects_sqlite_compatibility_and_retains_ids` (1 edge(s))
