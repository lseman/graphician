# Community 216

## Overview

- **Size**: 23 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_stale_graph_is_released_even_when_reloading_fails | function | tests/test_response_cache_freshness.py | 147-166 |
| loads | function | - | - |
| test_dense_group_is_retained_when_no_valid_subdivision_exists | function | tests/test_community_splitting_regressions.py | 22-30 |
| ref | function | - | - |
| dumps | function | - | - |
| community_split_json | function | src/graphician/interfaces/cli/response/architecture.py | 76-106 |
| asdict | function | - | - |
| __init__ | method | src/graphician/core/edge.py | 62-64 |
| test_non_score_metadata_preserves_snapshot_and_serialization | function | tests/test_edge_confidence_scores.py | 74-88 |
| test_native_data_flow_matches_python_fallback | function | tests/test_native_engine.py | 334-356 |
| deepcopy | function | - | - |
| test_observers_do_not_change_equality_serialization_or_graph_lifetime | function | tests/test_snapshot_edge_mutation.py | 79-90 |
| collect | function | - | - |
| _watch_native_snapshot | method | src/graphician/core/edge.py | 180-189 |
| gc | module | . | 1-1 |
| test_cache_eviction_releases_old_graph_and_keeps_recent_queries | function | tests/test_response_cache_freshness.py | 113-144 |
| architecture_graph | function | src/graphician/analysis/architecture.py | 22-43 |
| test_projection_cache_tracks_graph_edits_without_sharing_mutable_data | function | tests/test_architecture_compiler_regressions.py | 61-70 |
| _dedup | function | src/graphician/interfaces/cli/response/__init__.py | 909-912 |
| ....analysis.dedup | module | . | 1-1 |
| recorded_load | function | tests/test_response_cache_freshness.py | 127-131 |
| clone | method | src/graphician/core/graph.py | 366-386 |
| OrderedDict | function | - | - |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_dedup** (criticality: 0.85, depth: 6)
- **flow::file::tests/test_architecture_compiler_regressions.py::test_projection_cache_tracks_graph_edits_without_sharing_mutable_data** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_community_splitting_regressions.py::test_dense_group_is_retained_when_no_valid_subdivision_exists** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_edge_confidence_scores.py::test_non_score_metadata_preserves_snapshot_and_serialization** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_native_engine.py::test_native_data_flow_matches_python_fallback** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_cache_freshness.py::test_cache_eviction_releases_old_graph_and_keeps_recent_queries** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_cache_freshness.py::test_stale_graph_is_released_even_when_reloading_fails** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_snapshot_edge_mutation.py::test_observers_do_not_change_equality_serialization_or_graph_lifetime** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph` (4 edge(s))
- `call::items` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (3 edge(s))
- `call::setattr` (2 edge(s))
- `file::tests/test_response_cache_freshness.py::status` (2 edge(s))
- `file::tests/test_response_cache_freshness.py::save` (2 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (2 edge(s))
- `stub::import::json::dumps` (2 edge(s))
- `call::append` (2 edge(s))
- `call::owner_ref` (2 edge(s))
- `call::find_by_qname` (2 edge(s))
- `call::reference` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_load_cached` (1 edge(s))
- `stub::import::pytest::raises` (1 edge(s))
- `file::tests/test_community_splitting_regressions.py::add_group` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/communities/split.py::_subgraph_with_mapping` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_graph_store_finalizer_closes_abandoned_connection` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_architecture` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/architecture.py::architecture_overview_json` (1 edge(s))
- `file::tests/test_architecture_compiler_regressions.py::test_compiler_evidence_preserves_proofs_and_invalidates_confidence_cache` (1 edge(s))
- `file::benchmarks/native_call_resolution.py::measure` (1 edge(s))
- `file::benchmarks/native_persistence.py::main` (1 edge(s))
- `file::benchmarks/native_type_resolution.py::measure` (1 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigram_candidates_intersects` (1 edge(s))
- `file::src/graphician/analysis/counterfactual.py::run_without_edges` (1 edge(s))
- `file::tests/test_merge_evidence_regressions.py::test_merge_preserves_receivers_confidence_and_self_loops` (1 edge(s))
- `file::tests/test_native_engine.py::test_large_flow_materialization_dispatches_native_with_python_parity` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_incremental_save_respects_sqlite_compatibility_and_retains_ids` (1 edge(s))
- `file::tests/test_snapshot_edge_mutation.py::test_graph_clone_observers_are_independent` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py` (1 edge(s))
