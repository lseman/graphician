# Community 249

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| generate_hints | function | src/graphician/interfaces/cli/response/hints.py | 181-208 |
| SessionState | class | src/graphician/interfaces/cli/response/hints.py | 157-178 |
| _build_related | function | src/graphician/interfaces/cli/response/hints.py | 262-281 |
| record_tool_call | method | src/graphician/interfaces/cli/response/hints.py | 165-168 |
| __init__ | method | src/graphician/interfaces/cli/response/hints.py | 160-163 |
| _session | function | src/graphician/interfaces/cli/response/__init__.py | 989-991 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/hints.py::_track_result` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/hints.py::_extract_warnings` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/hints.py::_build_next_steps` (1 edge(s))
- `call::add` (1 edge(s))
- `call::get` (1 edge(s))
- `call::pop` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_tool_response` (1 edge(s))
