# Community 698

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _simple_paths | function | src/graphician/interfaces/cli/response/paths.py | 98-169 |
| test_path_response_resolves_names_and_returns_weighted_nodes | function | tests/test_response_operations_contracts.py | 48-55 |
| handle_paths | function | src/graphician/interfaces/cli/response/paths.py | 14-73 |
| _ids_match | function | src/graphician/interfaces/cli/response/paths.py | 91-95 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/paths.py::handle_paths** (criticality: 0.90, depth: 4)
- **flow::file::tests/test_response_operations_contracts.py::test_path_response_resolves_names_and_returns_weighted_nodes** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::append` (4 edge(s))
- `call::get` (3 edge(s))
- `call::score` (2 edge(s))
- `call::sort` (1 edge(s))
- `call::add` (1 edge(s))
- `call::extend` (1 edge(s))
- `call::in_neighbors` (1 edge(s))
- `call::out_neighbors` (1 edge(s))
- `call::popleft` (1 edge(s))
- `file::src/graphician/analysis/paths.py::WeightedPath` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::collections::deque` (1 edge(s))
- `file::tests/test_response_operations_contracts.py::_graph` (1 edge(s))
- `call::nodes` (1 edge(s))
- `call::node` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_paths` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
