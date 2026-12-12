# Community 213

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| dataclass | function | - | - |
| EdgeId | class | src/graphician/core/id.py | 15-17 |
| run_without_edges | function | src/graphician/analysis/counterfactual.py | 14-30 |
| test_counterfactual_clones_graph_and_drops_only_requested_edges | function | tests/test_analysis_contracts.py | 59-68 |

## Execution Flows

- **flow::file::tests/test_analysis_contracts.py::test_counterfactual_clones_graph_and_drops_only_requested_edges** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::remove_edge` (1 edge(s))
- `call::sort` (1 edge(s))
- `call::append` (1 edge(s))
- `call::edge_index` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::clone` (1 edge(s))
- `call::edge_count` (1 edge(s))
- `call::node_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::tests/test_analysis_contracts.py::_graph` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/adjacency.py` (1 edge(s))
- `file::src/graphician/analysis/quality_baseline.py` (1 edge(s))
- `file::src/graphician/core/id.py` (1 edge(s))
- `file::src/graphician/extraction/compiler.py` (1 edge(s))
- `file::src/graphician/extraction/flows/index.py` (1 edge(s))
- `file::src/graphician/extraction/patterns/framework_patterns.py` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py` (1 edge(s))
- `file::src/graphician/persistence/store.py` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (1 edge(s))
- `file::src/graphician/extraction/type_resolution.py::resolve_type_placeholders` (1 edge(s))
