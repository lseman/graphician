# Community 302

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _ids_match | function | src/graphician/interfaces/cli/response/impact.py | 205-209 |
| test_impact_hub_and_god_node_responses_cover_directions_and_limits | function | tests/test_response_operations_contracts.py | 58-67 |
| handle_god_nodes | function | src/graphician/interfaces/cli/response/impact.py | 82-129 |
| handle_impact | function | src/graphician/interfaces/cli/response/impact.py | 12-79 |
| hub_nodes_json | function | src/graphician/interfaces/cli/response/impact.py | 132-167 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/impact.py::handle_impact** (criticality: 0.90, depth: 3)
- **flow::file::tests/test_response_operations_contracts.py::test_impact_hub_and_god_node_responses_cover_directions_and_limits** (criticality: 0.65, depth: 4)
- **flow::file::src/graphician/interfaces/cli/response/impact.py::handle_god_nodes** (criticality: 0.60, depth: 1)

## Dependencies

### Outgoing

- `call::append` (4 edge(s))
- `call::nodes` (3 edge(s))
- `call::node` (3 edge(s))
- `call::get` (3 edge(s))
- `stub::python::list` (3 edge(s))
- `call::sort` (2 edge(s))
- `call::items` (2 edge(s))
- `call::edges` (2 edge(s))
- `file::tests/test_response_operations_contracts.py::_graph` (1 edge(s))
- `call::add` (1 edge(s))
- `call::extend` (1 edge(s))
- `call::popleft` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/impact.py::_in_ids` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/impact.py::_out_ids` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/impact.py::_resolve` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/analysis.py::diagnostics_json` (1 edge(s))
