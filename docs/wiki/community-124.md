# Community 124

## Overview

- **Size**: 48 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| detect_communities | function | src/graphician/analysis/communities/leiden.py | 345-379 |
| _detect_communities | function | src/graphician/interfaces/cli/response/analysis.py | 374-379 |
| aggregate | function | src/graphician/analysis/communities/core.py | 191-234 |
| CommunityOptions | class | src/graphician/analysis/communities/core.py | 21-31 |
| infomap | function | src/graphician/analysis/communities/infomap.py | 73-93 |
| _local_move | function | src/graphician/analysis/communities/leiden.py | 118-196 |
| louvain_with_options | function | src/graphician/analysis/communities/louvain.py | 50-70 |
| betweenness_centrality | function | - | - |
| find_hub_nodes | function | src/graphician/analysis/communities/nodes.py | 65-85 |
| _refinement_phase | function | src/graphician/analysis/communities/leiden.py | 199-339 |
| _run_multilevel_louvain | function | src/graphician/analysis/communities/louvain.py | 73-107 |
| _op_architecture | method | src/graphician/interfaces/transport/mcp.py | 709-721 |
| test_community_node_rankings_work_without_scipy | function | tests/test_community_auxiliary_contracts.py | 44-54 |
| compute_centrality | function | src/graphician/analysis/communities/nodes.py | 112-146 |
| _get_communities | method | src/graphician/interfaces/transport/http.py | 208-222 |
| find_bridge_nodes | function | src/graphician/analysis/communities/nodes.py | 16-62 |
| _precompute_incremental | function | src/graphician/analysis/communities/infomap.py | 400-443 |
| original_nodes | method | src/graphician/analysis/communities/core.py | 145-148 |
| _run_infomap_multilevel | function | src/graphician/analysis/communities/infomap.py | 119-222 |
| _run_multilevel_leiden | function | src/graphician/analysis/communities/leiden.py | 80-115 |
| _labels_for_original | function | src/graphician/analysis/communities/infomap.py | 225-229 |
| leiden_with_options | function | src/graphician/analysis/communities/leiden.py | 57-77 |
| _random_walk_init | function | src/graphician/analysis/communities/infomap.py | 235-296 |
| infomap_with_options | function | src/graphician/analysis/communities/infomap.py | 96-116 |
| leiden | function | src/graphician/analysis/communities/leiden.py | 34-54 |
| _infomap_refinement | function | src/graphician/analysis/communities/infomap.py | 571-680 |
| enforce_connected | function | src/graphician/analysis/communities/core.py | 237-308 |
| test_community_detection_retains_native_snapshot_between_queries | function | tests/test_architecture_compiler_regressions.py | 74-81 |
| build_csr_from_working | function | src/graphician/analysis/communities/numba_accel.py | 32-56 |
| louvain | function | src/graphician/analysis/communities/louvain.py | 30-47 |
| ...analysis.communities | module | . | 1-1 |
| from_graph | method | src/graphician/analysis/communities/core.py | 93-140 |
| _compute_communities | function | src/graphician/interfaces/cli/wiki.py | 143-187 |
| knowledge_gaps | function | src/graphician/analysis/communities/gaps.py | 15-124 |
| detect_communities | function | src/graphician/analysis/communities/infomap.py | 686-719 |
| is_rank_noise | function | src/graphician/analysis/communities/nodes.py | 149-179 |
| WorkingGraph | class | src/graphician/analysis/communities/core.py | 67-148 |
| _local_move | function | src/graphician/analysis/communities/louvain.py | 110-185 |
| find_god_nodes | function | src/graphician/analysis/communities/nodes.py | 88-109 |
| _compute_lmdl | function | src/graphician/analysis/communities/infomap.py | 302-342 |
| len | method | src/graphician/analysis/communities/core.py | 142-143 |
| _infomap_local_move | function | src/graphician/analysis/communities/infomap.py | 517-565 |
| detect_communities | function | src/graphician/analysis/communities/louvain.py | 191-239 |

## Execution Flows

- **flow::file::src/graphician/analysis/communities/infomap.py::detect_communities** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/analysis/communities/infomap.py::infomap** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/analysis/communities/leiden.py::detect_communities** (criticality: 0.85, depth: 5)
- **flow::file::src/graphician/analysis/communities/leiden.py::leiden** (criticality: 0.85, depth: 5)
- **flow::file::tests/test_architecture_compiler_regressions.py::test_community_detection_retains_native_snapshot_between_queries** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_community_auxiliary_contracts.py::test_community_node_rankings_work_without_scipy** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::items` (28 edge(s))
- `call::append` (22 edge(s))
- `call::get` (22 edge(s))
- `stub::import::collections::defaultdict` (10 edge(s))
- `file::src/graphician/analysis/communities/utils.py::_to_networkx` (6 edge(s))
- `call::add` (5 edge(s))
- `file::src/graphician/analysis/communities/core.py::densify` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (5 edge(s))
- `call::to_undirected` (4 edge(s))
- `call::setdefault` (3 edge(s))
- `file::src/graphician/analysis/communities/utils.py::_node_summary` (3 edge(s))
- `file::src/graphician/analysis/communities/utils.py::_find_cross_community_edges` (3 edge(s))
- `file::src/graphician/analysis/communities/utils.py::_modularity` (3 edge(s))
- `call::tolist` (3 edge(s))
- `file::src/graphician/analysis/communities/numba_accel.py::has_numba` (3 edge(s))

### Incoming

- `file::src/graphician/analysis/communities/split.py::split_oversized` (5 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (4 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_architecture` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::bridge_nodes_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::surprises_json` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_op_wiki` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_op_report` (1 edge(s))
- `file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::_serve_graph` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_bridge_nodes` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/architecture.py::architecture_overview_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::_generate_wiki` (1 edge(s))
- `file::tests/test_community_auxiliary_contracts.py::test_knowledge_gaps_reports_isolates_hotspots_and_single_file_communities` (1 edge(s))
- `file::tests/test_community_auxiliary_contracts.py::test_edgeless_knowledge_gaps_support_sparse_graph_ids` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_cohesion` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_quality` (1 edge(s))
