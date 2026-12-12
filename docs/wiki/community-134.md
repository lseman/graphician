# Community 134

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_interface_edits_rebuild | function | tests/test_incremental_in_place.py | 152-159 |
| test_enrichment_edges_of_the_edited_file_are_dropped | function | tests/test_incremental_in_place.py | 229-244 |
| test_added_and_deleted_files_rebuild | function | tests/test_incremental_in_place.py | 189-199 |
| test_successive_edits_to_several_files_stay_exact | function | tests/test_incremental_in_place.py | 132-141 |
| cmd_update | function | src/graphician/interfaces/cli/__init__.py | 593-598 |
| test_document_links_to_placeholders_follow_calls | function | tests/test_incremental_in_place.py | 173-185 |
| test_patched_rows_keep_ids_and_introducing_revisions | function | tests/test_incremental_in_place.py | 247-263 |
| test_body_edits_are_patched_like_a_clean_build | function | tests/test_incremental_in_place.py | 120-129 |
| _edit | function | tests/test_incremental_in_place.py | 95-99 |
| test_updates_rebuild_when_the_stored_graph_cannot_be_patched | function | tests/test_incremental_in_place.py | 203-226 |

## Execution Flows

- **flow::file::tests/test_incremental_in_place.py::test_added_and_deleted_files_rebuild** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_body_edits_are_patched_like_a_clean_build** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_document_links_to_placeholders_follow_calls** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_enrichment_edges_of_the_edited_file_are_dropped** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_interface_edits_rebuild** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_patched_rows_keep_ids_and_introducing_revisions** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_successive_edits_to_several_files_stay_exact** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_incremental_in_place.py::test_updates_rebuild_when_the_stored_graph_cannot_be_patched** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `file::tests/test_incremental_in_place.py::_assert_matches_clean_build` (7 edge(s))
- `call::write_text` (4 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (3 edge(s))
- `call::save_graph_incremental` (2 edge(s))
- `call::get_file_hashes` (2 edge(s))
- `call::load_graph` (2 edge(s))
- `call::execute` (2 edge(s))
- `call::commit` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::inferred` (1 edge(s))
- `call::unlink` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_update_locked` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_foreground_index_lock` (1 edge(s))
- `stub::import::argparse::Namespace` (1 edge(s))

### Incoming

- `file::tests/test_fragment_refresh.py::test_vanished_files_lose_their_fragments` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_enrichment_edges_survive_while_their_source_is_unchanged` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_existing_rows_keep_the_revision_that_introduced_them` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_compiler_upgrades_to_extracted_calls_survive_an_update` (1 edge(s))
- `file::tests/test_fragment_refresh.py::test_updates_keep_a_snapshot_only_when_asked` (1 edge(s))
