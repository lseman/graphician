# Community 649

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _rust_symbols | function | src/graphician/extraction/rust_analyzer.py | 102-117 |
| _symbol_character | function | src/graphician/extraction/rust_analyzer.py | 120-126 |
| _RustSymbol | class | src/graphician/extraction/rust_analyzer.py | 40-44 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (1 edge(s))
- `call::is_absolute` (1 edge(s))
- `call::endswith` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `call::find` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `call::read_text` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/rust_analyzer.py::enrich_with_rust_analyzer` (1 edge(s))
