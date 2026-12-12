# Community 241

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| log | function | - | - |
| _compute_idf | function | src/graphician/analysis/search/trigram_index.py | 207-230 |
| test_idf_is_independent_of_query_order | function | tests/test_search_context_regressions.py | 20-28 |

## Execution Flows

- **flow::file::tests/test_search_context_regressions.py::test_idf_is_independent_of_query_order** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::lower` (2 edge(s))
- `call::items` (1 edge(s))
- `call::keys` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `stub::python::dict` (1 edge(s))
- `stub::rust::diesel` (1 edge(s))
- `file::tests/test_search_context_regressions.py::definition` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/trigram_index.py::_score_tiered` (1 edge(s))
