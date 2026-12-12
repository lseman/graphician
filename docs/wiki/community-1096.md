# Community 1096

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| get_all_start_methods | function | - | - |
| ProcessPoolExecutor | function | - | - |
| extract_in_processes | function | src/graphician/extraction/parallel.py | 58-79 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::map` (1 edge(s))
- `call::set_forkserver_preload` (1 edge(s))
- `call::get_start_method` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::python::str` (1 edge(s))
- `stub::import::multiprocessing::get_context` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_extract_all` (1 edge(s))
