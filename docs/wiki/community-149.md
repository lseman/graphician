# Community 149

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestTemporal | class | tests/test_response_contracts.py | 146-162 |
| is_active_at | function | src/graphician/interfaces/cli/response/temporal.py | 78-90 |
| ..cli.response.temporal | module | . | 1-1 |
| temporal_diff | function | src/graphician/interfaces/cli/response/temporal.py | 93-156 |
| _op_differential | method | src/graphician/interfaces/transport/mcp.py | 751-758 |
| test_differential_json_no_temporal_data | method | tests/test_response_contracts.py | 156-162 |
| test_differential_json_basic | method | tests/test_response_contracts.py | 149-154 |
| graph_diff_json | function | src/graphician/interfaces/cli/response/temporal.py | 236-296 |
| ChangedEdge | class | src/graphician/interfaces/cli/response/temporal.py | 30-36 |
| differential_json | function | src/graphician/interfaces/cli/response/temporal.py | 302-384 |

## Execution Flows

- **flow::file::tests/test_response_contracts.py::TestTemporal::test_differential_json_basic** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_response_contracts.py::TestTemporal::test_differential_json_no_temporal_data** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::sort` (4 edge(s))
- `call::append` (4 edge(s))
- `call::edges` (3 edge(s))
- `call::nodes` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/temporal.py::_edges_json` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/temporal.py::_nodes_json` (2 edge(s))
- `call::is_ancestor` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/temporal.py::TemporalDiff` (1 edge(s))
- `call::get` (1 edge(s))
- `call::changed_nodes` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_graph_diff` (1 edge(s))
