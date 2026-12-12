# Community 1234

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| node_count | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::tests/test_extractor_contracts.py::test_manifest_extractors_handle_missing_and_invalid_files` (2 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_quality` (1 edge(s))
- `file::src/graphician/analysis/quality.py::community_quality` (1 edge(s))
- `file::src/graphician/evaluation.py::_affected_files` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::build` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_files` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
- `file::tests/test_analysis_contracts.py::test_counterfactual_clones_graph_and_drops_only_requested_edges` (1 edge(s))
- `file::tests/test_community_auxiliary_contracts.py::test_subgraph_builder_preserves_only_selected_nodes_and_internal_edges` (1 edge(s))
- `file::tests/test_on_demand_analysis.py::test_batched_removal_matches_one_at_a_time_removal` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_store_helpers_and_payload_round_trip_preserve_graph_contract` (1 edge(s))
