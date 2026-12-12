# Community 644

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _ts_python_target_name | function | src/graphician/extraction/data_flow.py | 644-666 |
| _ts_python_read_names | function | src/graphician/extraction/data_flow.py | 335-397 |
| _ts_extract_python_assignment | function | src/graphician/extraction/data_flow.py | 418-538 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::decode` (6 edge(s))
- `call::child_by_field_name` (5 edge(s))
- `call::append` (4 edge(s))
- `call::add` (4 edge(s))
- `call::extend` (3 edge(s))
- `call::pop` (3 edge(s))
- `call::split` (2 edge(s))
- `call::join` (1 edge(s))
- `stub::python::builtins` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::DataFlowEdge` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_node_text` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_python_flow_edge` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_has_edge_kind` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::ensure_variable_node` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/data_flow.py::_ts_extract_python_return` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python::walk` (1 edge(s))
