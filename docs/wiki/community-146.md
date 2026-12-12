# Community 146

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_generic_event_entry | function | src/graphician/extraction/flows/entry_points.py | 92-103 |
| _is_python_framework_entry | function | src/graphician/extraction/flows/entry_points.py | 45-69 |
| _is_framework_entry | function | src/graphician/extraction/flows/entry_points.py | 36-42 |
| detect_entry_points | function | src/graphician/extraction/flows/entry_points.py | 10-33 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::startswith` (3 edge(s))
- `stub::python::list` (1 edge(s))
- `call::join` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/extraction/flows/entry_points.py::_is_js_ts_framework_entry` (1 edge(s))
- `call::append` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::in_neighbors` (1 edge(s))
- `file::src/graphician/extraction/flows/trace.py::_is_test_node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/flows/index.py::trace_flows` (1 edge(s))
