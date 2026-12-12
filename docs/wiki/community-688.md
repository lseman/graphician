# Community 688

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| close | method | src/graphician/extraction/rust_analyzer.py | 236-246 |
| __enter__ | method | src/graphician/extraction/rust_analyzer.py | 248-249 |
| _LspClient | class | src/graphician/extraction/rust_analyzer.py | 182-252 |
| request | method | src/graphician/extraction/rust_analyzer.py | 215-226 |
| __exit__ | method | src/graphician/extraction/rust_analyzer.py | 251-252 |

## Execution Flows

- **flow::file::src/graphician/extraction/rust_analyzer.py::_LspClient::__exit__** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `call::kill` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_LspClient::notify` (1 edge(s))
- `stub::cpp::boost_thread` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_LspClient::_write` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_read_message` (1 edge(s))
- `stub::python::RuntimeError` (1 edge(s))
