# Community 1270

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_private_callback | function | src/graphician/extraction/incremental.py | 40-42 |
| interface_signature | function | src/graphician/extraction/incremental.py | 45-72 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (1 edge(s))
- `call::fullmatch` (1 edge(s))
- `call::sub` (1 edge(s))
- `call::append` (1 edge(s))
- `call::items` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_detect_ffi_boundaries` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `file::src/graphician/extraction/incremental.py::_call_placeholders` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))
- `stub::python::Index` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
