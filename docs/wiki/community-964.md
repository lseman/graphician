# Community 964

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| has | method | src/graphician/extraction/fragments.py | 39-41 |
| FragmentCache | class | src/graphician/extraction/fragments.py | 33-47 |
| get | method | src/graphician/extraction/fragments.py | 43-44 |
| put | method | src/graphician/extraction/fragments.py | 46-47 |

## Execution Flows

- **flow::file::src/graphician/extraction/fragments.py::FragmentCache::get** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `call::get` (1 edge(s))
- `stub::import::dataclasses::field` (1 edge(s))
- `file::src/graphician/extraction/fragments.py::decode_fragment` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/refresh.py::full_graph` (1 edge(s))
