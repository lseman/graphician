# Community 199

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_ambiguous_and_noncall_edges_do_not_enter_diffusion | function | tests/test_graph_reranking_ablation.py | 30-36 |
| test_within_file_control_preserves_every_file_slot_and_candidate | function | tests/test_graph_reranking_ablation.py | 17-22 |
| test_zero_weight_is_an_exact_control | function | tests/test_graph_reranking_ablation.py | 25-27 |
| preserve_file_slots | function | evaluate/experiment_graph_reranking.py | 62-67 |
| rerank | function | evaluate/experiment_graph_reranking.py | 28-59 |
| experiment | function | evaluate/experiment_graph_reranking.py | 70-110 |

## Execution Flows

- **flow::file::tests/test_graph_reranking_ablation.py::test_ambiguous_and_noncall_edges_do_not_enter_diffusion** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_graph_reranking_ablation.py::test_within_file_control_preserves_every_file_slot_and_candidate** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_graph_reranking_ablation.py::test_zero_weight_is_an_exact_control** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `file::tests/test_graph_reranking_ablation.py::fixture` (3 edge(s))
- `call::append` (2 edge(s))
- `call::add` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_relative` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `call::popleft` (1 edge(s))
- `stub::import::collections::defaultdict` (1 edge(s))
- `call::values` (1 edge(s))
- `call::items` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::out_neighbors` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))

### Incoming

- `file::evaluate/experiment_graph_reranking.py` (1 edge(s))
