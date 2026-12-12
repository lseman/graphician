# Community 87

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extract | function | src/graphician/extraction/pipeline.py | 229-242 |
| filesystem | class | <cpp-stdlib:filesystem> | 0-0 |
| with_fallback | function | src/graphician/extraction/pipeline.py | 225-244 |

## Execution Flows

- **flow::file::src/graphician/extraction/pipeline.py::_dedicated_extractors::with_fallback::extract** (criticality: 0.85, depth: 3)

## Dependencies

### Outgoing

- `call::warning` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::merge` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))
- `stub::rust::axum` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::_dedicated_extractors` (1 edge(s))
