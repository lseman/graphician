# Community 54

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _write_not_found | function | src/graphician/interfaces/cli/serve.py | 67-79 |
| _read_static | function | src/graphician/interfaces/cli/serve.py | 29-34 |
| _handle_request | function | src/graphician/interfaces/cli/serve.py | 115-139 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::encode` (2 edge(s))
- `call::sendall` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `call::read_text` (1 edge(s))
- `call::exists` (1 edge(s))
- `call::startswith` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_write_response` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_search_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_query_param` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_graph_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_parse_request` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/serve.py` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::cmd_serve` (1 edge(s))
