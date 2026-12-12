# Community 52

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| __post_init__ | method | src/graphician/analysis/adjacency.py | 41-61 |
| test_custom_weights | method | tests/test_adjacency_and_dedup.py | 52-56 |
| test_edge_weight_excludes_ambiguous | method | tests/test_adjacency_and_dedup.py | 29-33 |
| edge_weight | method | src/graphician/analysis/adjacency.py | 63-71 |
| test_exclude_ambiguous_true | method | tests/test_adjacency_and_dedup.py | 41-44 |
| test_edge_weight_with_extracted | method | tests/test_adjacency_and_dedup.py | 35-39 |
| test_exclude_ambiguous_false | method | tests/test_adjacency_and_dedup.py | 46-50 |
| AdjacencyConfig | class | src/graphician/analysis/adjacency.py | 26-71 |
| TestAdjacencyConfig | class | tests/test_adjacency_and_dedup.py | 19-56 |
| test_default_weights | method | tests/test_adjacency_and_dedup.py | 22-27 |

## Execution Flows

- **flow::file::tests/test_adjacency_and_dedup.py::TestAdjacencyConfig::test_custom_weights** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestAdjacencyConfig::test_edge_weight_excludes_ambiguous** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestAdjacencyConfig::test_edge_weight_with_extracted** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestAdjacencyConfig::test_exclude_ambiguous_false** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestAdjacencyConfig::test_exclude_ambiguous_true** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `file::src/graphician/core/edge.py::Edge::ambiguous` (3 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (2 edge(s))
- `call::__setattr__` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::score` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/adjacency.py::build_adjacency_matrix` (2 edge(s))
- `file::src/graphician/analysis/centrality.py::_weighted_pagerank` (1 edge(s))
- `file::tests/test_adjacency_and_dedup.py::TestBuildAdjacencyMatrix::test_exclude_ambiguous_edges` (1 edge(s))
