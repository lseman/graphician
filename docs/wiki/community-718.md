# Community 718

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| Namespace | function | - | - |
| project | function | tests/test_incremental_in_place.py | 46-54 |
| _clean_contents | function | tests/test_fragment_refresh.py | 41-45 |
| _assert_matches_clean_build | function | tests/test_incremental_in_place.py | 88-92 |
| _parsed | function | tests/test_fragment_refresh.py | 48-57 |
| cmd_build | function | src/graphician/interfaces/cli/__init__.py | 474-479 |
| project | function | tests/test_fragment_refresh.py | 20-29 |
| test_force_build_parses_every_file | function | tests/test_fragment_refresh.py | 84-91 |
| test_foreground_extraction_failure_releases_project_lock | function | tests/test_foreground_index_lock.py | 82-103 |
| record | function | tests/test_fragment_refresh.py | 52-54 |

## Execution Flows

- **flow::file::tests/test_foreground_index_lock.py::test_foreground_extraction_failure_releases_project_lock** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_fragment_refresh.py::_clean_contents** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_fragment_refresh.py::project** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_fragment_refresh.py::test_force_build_parses_every_file** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::_assert_matches_clean_build** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::project** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::write_text` (6 edge(s))
- `call::mkdir` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_build_full` (2 edge(s))
- `call::unlink` (2 edge(s))
- `call::setattr` (2 edge(s))
- `call::items` (1 edge(s))
- `call::delenv` (1 edge(s))
- `file::tests/test_fragment_refresh.py::_contents` (1 edge(s))
- `file::tests/test_incremental_in_place.py::_contents` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_build_locked` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_foreground_index_lock` (1 edge(s))
- `call::find_by_qname` (1 edge(s))
- `call::load_graph` (1 edge(s))
- `call::command` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))

### Incoming

- `file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock` (2 edge(s))
- `file::tests/test_fragment_refresh.py::test_update_matches_clean_build_and_parses_only_changes` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_update` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_body_edits_are_patched_like_a_clean_build` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_successive_edits_to_several_files_stay_exact` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_interface_edits_rebuild` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_document_links_to_placeholders_follow_calls` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_added_and_deleted_files_rebuild` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_updates_rebuild_when_the_stored_graph_cannot_be_patched` (1 edge(s))
- `file::tests/test_incremental_in_place.py::test_enrichment_edges_of_the_edited_file_are_dropped` (1 edge(s))
