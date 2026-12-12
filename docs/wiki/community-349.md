# Community 349

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _response | function | src/graphician/interfaces/transport/jsonl_worker.py | 203-223 |
| axum | class | <rust-stdlib:axum> | 0-0 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (2 edge(s))
- `call::join` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `stub::python::TypeError` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/jsonl_worker.py::serve` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_dedicated_extractors::with_fallback::extract` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::main` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_dispatch` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::cmd_serve` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_handle_prompt_get` (1 edge(s))
