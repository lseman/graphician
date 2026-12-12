# Community 154

## Overview

- **Size**: 48 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _qname_or_placeholder | function | src/graphician/analysis/utilities.py | 59-62 |
| find_paths | function | src/graphician/analysis/paths.py | 138-179 |
| _bfs_optimized | function | src/graphician/analysis/paths.py | 437-470 |
| NodeId | class | src/graphician/core/id.py | 9-11 |
| test_paths_and_callers_use_numeric_inference_scores | function | tests/test_edge_confidence_scores.py | 26-36 |
| TestCalleesOf | class | tests/test_analysis_new.py | 51-60 |
| test_empty_for_root | method | tests/test_analysis_new.py | 69-72 |
| test_returns_weighted_paths | method | tests/test_analysis_new.py | 105-114 |
| TestFindPaths | class | tests/test_analysis_new.py | 85-101 |
| test_returns_all_callers | method | tests/test_analysis_new.py | 64-67 |
| test_returns_all_call_targets | method | tests/test_analysis_new.py | 52-55 |
| _has_numba_algs | function | src/graphician/analysis/graph_algorithms.py | 391-394 |
| Component | class | src/graphician/analysis/graph_algorithms.py | 23-25 |
| test_with_target | method | tests/test_analysis_new.py | 91-101 |
| test_empty_for_leaf | method | tests/test_analysis_new.py | 57-60 |
| find_articulation_points | function | src/graphician/analysis/analysis_tools.py | 85-103 |
| _node_summary | function | src/graphician/analysis/communities/utils.py | 13-21 |
| test_returns_all_paths | method | tests/test_analysis_new.py | 86-89 |
| _traverse | function | src/graphician/analysis/paths.py | 406-434 |
| find_cycles | function | src/graphician/analysis/analysis_tools.py | 34-82 |
| _extract_imports | method | src/graphician/extraction/pipeline.py | 870-878 |
| test_leaf_is_zero | method | tests/test_analysis_new.py | 80-82 |
| approx_betweenness | function | src/graphician/analysis/graph_algorithms.py | 179-259 |
| test_linear_chain | method | tests/test_analysis_new.py | 76-78 |
| test_creation | method | tests/test_core.py | 10-12 |
| _find_fan_out | function | src/graphician/analysis/analysis_tools.py | 325-341 |
| TestFindTopPaths | class | tests/test_analysis_new.py | 104-140 |
| .numba_graph_algs | module | . | 1-1 |
| test_structural_cycles_cores_bridges_and_articulation_points | function | tests/test_structure_contracts.py | 30-47 |
| TestNodeId | class | tests/test_core.py | 9-20 |
| _walk_imports | method | src/graphician/extraction/pipeline.py | 880-899 |
| TestMaxDepthFrom | class | tests/test_analysis_new.py | 75-82 |
| max_depth_from | function | src/graphician/analysis/paths.py | 380-403 |
| _articulation_points | function | src/graphician/analysis/graph_algorithms.py | 262-373 |
| callees_of | function | src/graphician/analysis/paths.py | 322-332 |
| _find_fan_in | function | src/graphician/analysis/analysis_tools.py | 306-322 |
| callers_of | function | src/graphician/analysis/paths.py | 335-377 |
| _parse_import_node | method | src/graphician/extraction/pipeline.py | 901-929 |
| _parse_require_node | method | src/graphician/extraction/pipeline.py | 947-962 |
| cyclic_components | function | src/graphician/analysis/graph_algorithms.py | 35-98 |
| TestCallersOf | class | tests/test_analysis_new.py | 63-72 |
| core_numbers | function | src/graphician/analysis/graph_algorithms.py | 101-176 |
| test_frozen | method | tests/test_core.py | 14-20 |
| .native | module | . | 1-1 |
| _parse_ts_import_node | method | src/graphician/extraction/pipeline.py | 931-945 |

## Execution Flows

- **flow::file::src/graphician/analysis/paths.py::_bfs_optimized** (criticality: 0.65, depth: 1)
- **flow::file::tests/test_analysis_new.py::TestCalleesOf::test_empty_for_leaf** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestCalleesOf::test_returns_all_call_targets** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestCallersOf::test_empty_for_root** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestCallersOf::test_returns_all_callers** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestFindPaths::test_returns_all_paths** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestFindPaths::test_with_target** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestFindTopPaths::test_returns_weighted_paths** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_analysis_new.py::TestMaxDepthFrom::test_leaf_is_zero** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestMaxDepthFrom::test_linear_chain** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::append` (20 edge(s))
- `stub::python::list` (17 edge(s))
- `call::add` (17 edge(s))
- `call::get` (14 edge(s))
- `file::tests/test_analysis_new.py::_make_graph` (9 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (7 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (6 edge(s))
- `call::decode` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::out_neighbors` (4 edge(s))
- `file::src/graphician/analysis/paths.py::PathQuery` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (4 edge(s))
- `stub::import::collections::defaultdict` (4 edge(s))
- `call::score` (3 edge(s))
- `call::popleft` (3 edge(s))

### Incoming

- `file::src/graphician/analysis/scoring.py::bridge_scores` (3 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestFindPaths::test_max_hops` (2 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestCalleesOf::test_max_hops` (2 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMaxDepthFrom::test_linear_chain` (2 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMaxDepthFrom::test_max_hops_limit` (2 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (2 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_motifs` (2 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_counterfactual` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::_find_diamonds` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::_find_feedback` (1 edge(s))
- `file::tests/test_edge_confidence_scores.py::test_legacy_extension_uses_scored_python_fallback_without_repeated_probes` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestFindPaths::test_direct_path` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestFindPaths::test_no_path` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestFindPaths::test_indirect_path` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::DocumentationIndex::search` (1 edge(s))
