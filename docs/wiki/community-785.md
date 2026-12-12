# Community 785

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _extract_rust_defs | function | src/graphician/analysis/control_flow.py | 206-217 |
| _extract_defs_uses | function | src/graphician/analysis/control_flow.py | 162-169 |
| _extract_python_uses | function | src/graphician/analysis/control_flow.py | 192-203 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::replace` (7 edge(s))
- `call::strip` (5 edge(s))
- `call::split` (3 edge(s))
- `call::append` (2 edge(s))
- `call::isidentifier` (2 edge(s))
- `call::startswith` (2 edge(s))
- `call::rstrip` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_ts_cpp_uses` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_ts_cpp_defs` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_rust_uses` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_python_defs` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/control_flow.py::build_cfg` (1 edge(s))
