# Community 42

## Overview

- **Size**: 32 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_empty_graph | method | tests/test_adjacency_and_dedup.py | 62-66 |
| array | function | - | - |
| build_scipy_adjacency | function | src/graphician/analysis/adjacency.py | 181-220 |
| zeros | function | - | - |
| build_weighted_adjacency_matrix | function | src/graphician/analysis/adjacency.py | 157-178 |
| build_transitions_matrix | function | src/graphician/analysis/adjacency.py | 245-281 |
| _pagerank_csr | function | src/graphician/analysis/numba_pagerank.py | 31-96 |
| _articulation_points_csr | function | src/graphician/analysis/numba_graph_algs.py | 288-382 |
| pagerank_csr | function | src/graphician/analysis/numba_pagerank.py | 137-174 |
| _edge_weight | function | src/graphician/analysis/centrality.py | 34-57 |
| numpy | module | . | 1-1 |
| compute_out_degree_matrix | function | src/graphician/analysis/adjacency.py | 223-242 |
| full | function | - | - |
| build_adjacency_matrix | function | src/graphician/analysis/adjacency.py | 74-154 |
| kcore_csr | function | src/graphician/analysis/numba_graph_algs.py | 414-428 |
| _compute_community_flow_csr | function | src/graphician/analysis/communities/numba_accel.py | 247-273 |
| _compute_lmdl_csr | function | src/graphician/analysis/communities/numba_accel.py | 277-356 |
| _weighted_pagerank | function | src/graphician/analysis/centrality.py | 93-211 |
| _weighted_transitions | function | src/graphician/analysis/centrality.py | 216-234 |
| _random_walk_init_csr | function | src/graphician/analysis/communities/numba_accel.py | 363-436 |
| _kcore_csr | function | src/graphician/analysis/numba_graph_algs.py | 183-281 |
| betweenness_approx_csr | function | src/graphician/analysis/numba_graph_algs.py | 393-411 |
| personalized_pagerank | function | src/graphician/analysis/centrality.py | 76-90 |
| _weighted_pagerank_csr | function | src/graphician/analysis/numba_pagerank.py | 100-134 |
| _betweenness_accumulate | function | src/graphician/analysis/numba_graph_algs.py | 101-176 |
| _betweenness_bfs_csr | function | src/graphician/analysis/numba_graph_algs.py | 37-97 |
| articulation_points_csr | function | src/graphician/analysis/numba_graph_algs.py | 431-445 |

## Execution Flows

- **flow::file::src/graphician/analysis/adjacency.py::build_scipy_adjacency** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/analysis/communities/numba_accel.py::_compute_lmdl_csr** (criticality: 0.65, depth: 1)
- **flow::file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_empty_graph** (criticality: 0.65, depth: 4)
- **flow::file::src/graphician/analysis/numba_graph_algs.py::_betweenness_bfs_csr** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `stub::python::list` (12 edge(s))
- `call::sum` (5 edge(s))
- `call::get` (5 edge(s))
- `call::append` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `file::src/graphician/analysis/adjacency.py::AdjacencyConfig` (2 edge(s))
- `call::items` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))
- `stub::import::scipy.sparse::csr_array` (1 edge(s))
- `stub::import::warnings::warn` (1 edge(s))
- `call::copy` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `call::node_filter` (1 edge(s))
- `file::src/graphician/analysis/adjacency.py::AdjacencyConfig::edge_weight` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/graph_algorithms.py::approx_betweenness` (3 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::_random_walk_init` (2 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::core_numbers` (2 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::_articulation_points` (2 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::_local_move` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::_local_move` (1 edge(s))
- `file::src/graphician/analysis/communities/numba_accel.py::build_csr_from_working` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildWeightedAdjacencyMatrix::test_degree_computation` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildTransitionsMatrix::test_transition_probs_sum_to_one` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestComputeOutDegreeMatrix::test_degree_values` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_graph_with_nodes_no_edges` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_graph_with_edges` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_exclude_ambiguous_edges` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_multiple_edge_kinds` (1 edge(s))
- `file::src/graphician/analysis/centrality.py::pagerank` (1 edge(s))
