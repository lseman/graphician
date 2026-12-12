# Community 1351

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| framework_matches | function | src/graphician/extraction/patterns/framework_patterns.py | 661-674 |
| _patterns | function | src/graphician/interfaces/cli/response/__init__.py | 915-935 |
| ....analysis.patterns | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_patterns** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `file::src/graphician/extraction/patterns/framework_patterns.py::detect_patterns` (1 edge(s))
- `file::src/graphician/analysis/patterns/matcher.py::detect_patterns` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
