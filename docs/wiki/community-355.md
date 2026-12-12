# Community 355

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| cmd_detect_changes | function | src/graphician/interfaces/cli/__init__.py | 1032-1055 |
| stdin.read | function | - | - |
| stdin.isatty | function | - | - |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_detect_changes** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::close` (1 edge(s))
- `call::load_graph` (1 edge(s))
- `file::src/graphician/analysis/changes/detection.py::detect_changes` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_load_store` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))
- `stub::import::sys::exit` (1 edge(s))
- `stub::import::subprocess::run` (1 edge(s))
