# Community 956

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| sched_getaffinity | function | - | - |
| worker_count | function | src/graphician/extraction/parallel.py | 29-38 |
| cpu_count | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::isdigit` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::os::environ.get` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_extract_all` (1 edge(s))
