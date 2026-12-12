# Community 233

## Overview

- **Size**: 19 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_setdefault_after_score_removal_restores_native_threshold_behavior | function | tests/test_edge_confidence_scores.py | 122-131 |
| detect_native | function | src/graphician/analysis/communities/native.py | 25-59 |
| native_graph | function | src/graphician/analysis/native.py | 16-44 |
| function | class | <cpp-stdlib:function> | 0-0 |
| test_legacy_extension_uses_scored_python_fallback_without_repeated_probes | function | tests/test_edge_confidence_scores.py | 160-176 |
| main | function | benchmarks/native_snapshot_lifetime.py | 48-74 |
| test_graph_clone_observers_are_independent | function | tests/test_snapshot_edge_mutation.py | 49-57 |
| test_shared_edge_refreshes_every_owning_graph | function | tests/test_snapshot_edge_mutation.py | 40-46 |
| remove_edge | method | src/graphician/core/graph.py | 394-403 |
| test_assigning_equivalent_edge_values_keeps_the_cached_snapshot | function | tests/test_snapshot_edge_mutation.py | 93-98 |
| test_partial_dictionary_update_failure_still_refreshes_native_snapshot | function | tests/test_edge_confidence_scores.py | 179-188 |
| test_shared_edge_with_two_ids_keeps_tracking_after_one_is_removed | function | tests/test_snapshot_edge_mutation.py | 69-76 |
| test_score_dictionary_changes_invalidate_native_snapshots | function | tests/test_edge_confidence_scores.py | 47-71 |
| test_detached_edges_do_not_invalidate_a_new_snapshot | function | tests/test_snapshot_edge_mutation.py | 60-66 |
| measure | function | benchmarks/native_snapshot_lifetime.py | 34-45 |
| test_edge_kind_mutation_refreshes_traversal | function | tests/test_snapshot_edge_mutation.py | 28-37 |

## Execution Flows

- **flow::file::benchmarks/native_snapshot_lifetime.py::main** (criticality: 0.95, depth: 4)
- **flow::file::tests/test_edge_confidence_scores.py::test_legacy_extension_uses_scored_python_fallback_without_repeated_probes** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_edge_confidence_scores.py::test_partial_dictionary_update_failure_still_refreshes_native_snapshot** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_edge_confidence_scores.py::test_score_dictionary_changes_invalidate_native_snapshots** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_edge_confidence_scores.py::test_setdefault_after_score_removal_restores_native_threshold_behavior** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_assigning_equivalent_edge_values_keeps_the_cached_snapshot** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_detached_edges_do_not_invalidate_a_new_snapshot** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_edge_kind_mutation_refreshes_traversal** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_graph_clone_observers_are_independent** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_shared_edge_refreshes_every_owning_graph** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `file::tests/test_snapshot_edge_mutation.py::fixture` (6 edge(s))
- `call::paths` (5 edge(s))
- `file::tests/test_edge_confidence_scores.py::fixture` (4 edge(s))
- `stub::import::pytest::skip` (3 edge(s))
- `call::append` (3 edge(s))
- `call::score` (2 edge(s))
- `stub::rust::diesel` (2 edge(s))
- `call::traverse` (2 edge(s))
- `call::setdefault` (1 edge(s))
- `call::items` (1 edge(s))
- `call::get` (1 edge(s))
- `call::RustCommunityOptions` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `call::NativeGraph` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/communities/infomap.py::infomap_with_options` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::leiden_with_options` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::louvain_with_options` (1 edge(s))
- `file::src/graphician/analysis/centrality.py::_weighted_pagerank` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_cohesion` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_quality` (1 edge(s))
- `file::src/graphician/analysis/flows/detection.py::compute_flows_with_options` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::cyclic_components` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::core_numbers` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::_articulation_points` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::find_motifs` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_paths` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_top_paths` (1 edge(s))
- `file::src/graphician/analysis/paths.py::callees_of` (1 edge(s))
