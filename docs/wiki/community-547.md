# Community 547

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _find_cycles | function | src/graphician/interfaces/cli/response/analysis.py | 382-424 |
| _dfs | function | src/graphician/interfaces/cli/response/analysis.py | 391-415 |
| _ids_match | function | src/graphician/interfaces/cli/response/analysis.py | 447-451 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/analysis.py::_find_cycles** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::add` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::append` (2 edge(s))
- `call::setdefault` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `call::index` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/analysis.py::bridge_nodes_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::gaps_json` (1 edge(s))
