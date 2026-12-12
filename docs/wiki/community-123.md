# Community 123

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| cmd_serve | function | src/graphician/interfaces/cli/__init__.py | 1253-1256 |
| socket | function | - | - |
| .serve | module | . | 1-1 |
| cmd_serve | function | src/graphician/interfaces/cli/serve.py | 273-314 |
| socket | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_serve** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::close` (2 edge(s))
- `call::warning` (1 edge(s))
- `call::setsockopt` (1 edge(s))
- `call::rsplit` (1 edge(s))
- `call::exists` (1 edge(s))
- `call::resolve` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_handle_request` (1 edge(s))
- `stub::import::sys::exit` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `stub::rust::axum` (1 edge(s))
