# Community 461

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| BridgeScore | class | src/graphician/analysis/scoring.py | 21-28 |
| ..core.edge | module | . | 1-1 |
| bridge_scores | function | src/graphician/analysis/scoring.py | 31-83 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (3 edge(s))
- `call::add` (2 edge(s))
- `call::sort` (1 edge(s))
- `call::append` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::approx_betweenness` (1 edge(s))
- `file::src/graphician/analysis/graph_algorithms.py::_articulation_points` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::collections::defaultdict` (1 edge(s))

### Incoming

- `file::tests/test_structure_contracts.py::test_structural_cycles_cores_bridges_and_articulation_points` (1 edge(s))
