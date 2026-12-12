# Community 504

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| __init__ | method | src/graphician/extraction/spring_di.py | 95-103 |
| _InjectionSite | class | src/graphician/extraction/spring_di.py | 92-103 |
| _collect_injection_sites | function | src/graphician/extraction/spring_di.py | 106-131 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (1 edge(s))
- `call::get` (1 edge(s))
- `call::startswith` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/spring_di.py::resolve_spring_injections` (1 edge(s))
