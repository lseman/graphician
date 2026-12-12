# Community 267

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_ignored | function | src/graphician/extraction/pipeline.py | 133-141 |
| _split_exclude_patterns | function | src/graphician/extraction/pipeline.py | 121-130 |
| path.normcase | function | - | - |
| _compile_ignore_patterns | function | src/graphician/extraction/pipeline.py | 94-118 |
| translate | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::import::re::compile` (2 edge(s))
- `call::matches` (1 edge(s))
- `call::as_posix` (1 edge(s))
- `call::add` (1 edge(s))
- `stub::python::builtins` (1 edge(s))
- `call::rstrip` (1 edge(s))
- `call::lstrip` (1 edge(s))
- `call::startswith` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_IgnoreRule` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::discover_files` (5 edge(s))
