# Community 913

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| urlparse | function | - | - |
| unquote | function | - | - |
| _resolve_call_item | function | src/graphician/extraction/rust_analyzer.py | 129-162 |
| _file_uri_to_path | function | src/graphician/extraction/rust_analyzer.py | 172-179 |
| _source_matches | function | src/graphician/extraction/rust_analyzer.py | 165-169 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (3 edge(s))
- `call::as_posix` (2 edge(s))
- `call::append` (1 edge(s))
- `call::relative_to` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `call::endswith` (1 edge(s))
- `call::replace` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/rust_analyzer.py::enrich_with_rust_analyzer` (1 edge(s))
