# Community 205

## Overview

- **Size**: 12 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_community_quality_handles_connected_singleton_and_empty_partitions | function | tests/test_analysis_contracts.py | 45-56 |
| defaultdict | function | - | - |
| CommunityQuality | class | src/graphician/analysis/quality.py | 17-29 |
| FlowIndex | class | src/graphician/extraction/flows/index.py | 43-58 |
| through | method | src/graphician/extraction/flows/index.py | 56-58 |
| by_node | method | src/graphician/extraction/flows/index.py | 49-54 |
| community_quality | function | src/graphician/analysis/quality.py | 73-159 |
| _build_traits_by_name | function | src/graphician/extraction/spring_di.py | 158-164 |
| community_cohesion | function | src/graphician/analysis/quality.py | 35-70 |
| __init__ | method | src/graphician/analysis/dedup/union_find.py | 19-21 |
| __init__ | method | src/graphician/core/graph.py | 36-52 |

## Execution Flows

- **flow::file::tests/test_analysis_contracts.py::test_community_quality_handles_connected_singleton_and_empty_partitions** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::get` (5 edge(s))
- `call::append` (3 edge(s))
- `call::items` (3 edge(s))
- `call::values` (3 edge(s))
- `stub::python::list` (2 edge(s))
- `file::tests/test_analysis_contracts.py::_graph` (1 edge(s))
- `call::edges` (1 edge(s))
- `call::node_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `call::add` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))

### Incoming

- `file::evaluate/experiment_graph_reranking.py::preserve_file_slots` (1 edge(s))
- `file::src/graphician/analysis/communities/core.py::WorkingGraph::from_graph` (1 edge(s))
- `file::src/graphician/analysis/communities/core.py::aggregate` (1 edge(s))
- `file::src/graphician/analysis/communities/core.py::enforce_connected` (1 edge(s))
- `file::src/graphician/analysis/communities/gaps.py::knowledge_gaps` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::_precompute_incremental` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::_infomap_refinement` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::_local_move` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::_refinement_phase` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::_local_move` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_cohesion` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_quality` (1 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (1 edge(s))
- `file::src/graphician/analysis/dedup/union_find.py::deduplicate_nodes` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::cyclic_components` (1 edge(s))
